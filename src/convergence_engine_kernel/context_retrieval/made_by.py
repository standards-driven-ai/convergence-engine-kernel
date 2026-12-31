"""The Changes that made a file, and a Change with what it relates to: from git history and commit trailers.

No metadata goes into code files: every commit names its one Change by a `Change-UUID` trailer
(`guideline:changes-and-commits`), and the index holds each commit HEAD reaches, the Changes it names and the paths it
changed (`index.refresh_history`). A file's Changes are those of every commit that changed it, under its current path or
one it had before a rename, and every Change whose `covers_documents` names it. A Change's bundle is its record, each document
it covers with the effect and the version that effect gave, each standard it conforms to at the version it names, the
Assumptions it relies on and the objections it resolves; its commits, on request, with the asked paths each changed and
a count of the rest, never every path. A Change that only migrated a subject carries no meaning for it and is left out,
counted, unless asked for.

A commit names the Assumptions its files rest on in `Relies-On-Assumption-UUID` trailers, which the index holds with the
paths of each (where squash merging is on, also the paths a relying Change stores): a file shows each Assumption it was
committed under, from the first such commit, and a Change's commits show the Assumptions each names
(decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap).

Every read here is set-based: the queries for a thousand subjects are the queries for one.
"""

import datetime
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

from convergence_engine_kernel.context_retrieval import git_state, store
from convergence_engine_kernel.context_retrieval.bundles import COMMIT, LISTED, Bundle, BundleEdge, Item
from convergence_engine_kernel.context_retrieval.commit_sections import labels_by_path
from convergence_engine_kernel.context_retrieval.index import HISTORY_SHALLOW
from convergence_engine_kernel.context_retrieval.relations import Reader, label
from convergence_engine_kernel.versions import queries
from convergence_engine_kernel.versions import store as versions_store
from convergence_engine_kernel.versions.change_records import MIGRATING_EFFECT
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import VersionIndex
from convergence_engine_kernel.versions.version_form import MergedVersion, PendingVersion, change_tag

CHANGE_KIND = "change"  # how a Change record's kind is cited
COVERS_FIELD = "covers_documents"
# A Change's relationships, as its kind declares them, and how the bundle names each.
CHANGE_RELATIONSHIPS = {
    COVERS_FIELD: "covers",
    "conforms_to": "conforms to",
    "relies_on_assumptions": "relies on",
    "resolves_objections": "resolves",
}
MADE_BY = "made by"
COMMIT_KEY_LENGTH = 12  # a commit's key in a bundle: long enough to stay unique in any repository the kernel serves
NOT_HELD = "not held here"
BEFORE_CHANGES = "before Changes"  # the one item standing for every commit that names no Change
BEFORE_CHANGES_KIND = "commits naming no Change"
COMMITTED_UNDER = "committed under"  # a file, or a commit, committed under an Assumption: never every file resting on it
COMMITTED_UNDER_IT = "committed under it"  # from an Assumption to a file committed under it
ASSUMPTION_KIND = "assumption"


@dataclass(frozen=True)
class Making:
    """A Change that made a subject: the commits naming it that changed one of the subject's paths, and whether its
    `covers_documents` names the subject."""

    change_uuid: str
    commits: tuple[str, ...]
    newest_order: int  # the history order of the newest of those commits; 0 when only its record names the subject
    covers_it: bool


@dataclass(frozen=True)
class MadeBy:
    """For each subject, its Changes newest first, and the commits that changed it naming no Change."""

    makings: dict[str, list[Making]]
    unnamed: dict[str, list[str]]
    changes: dict[str, store.Document]  # each Change's record here, by UUID
    asked_paths: dict[str, set[str]]  # each commit -> the subjects' paths it changed, under the name each had then
    rests_on: dict[str, dict[str, str]] = field(default_factory=dict)  # subject -> Assumption -> its first commit holding it there
    migrations_left_out: dict[str, list[str]] = field(default_factory=dict)  # subject -> the Changes that only migrated it


def made_by(
    reader: Reader,
    subject_paths: Mapping[str, Iterable[str]],
    covered: Mapping[str, Iterable[store.Document]],
    migrations: bool = False,
) -> MadeBy:
    """The Changes that made each subject: those of every commit that changed one of its paths, and those whose
    `covers_documents` names one of its documents (`covered`). A Change that only migrated a subject (it covers the subject's
    document only as `migrated`, or covers nothing but `migrated` documents) carries no meaning for it, so it is left out and
    counted, unless `migrations`. Four queries however many subjects."""
    pairs = [(subject, path) for subject, paths in subject_paths.items() for path in paths]
    rows = store.path_commits(reader.conn, pairs)
    by_document = {document.file_id: subject for subject, documents in covered.items() for document in documents}
    documents = [document for found in covered.values() for document in found]
    covering = [edge for edge in store.inbound_many(reader.conn, documents) if edge.relation == COVERS_FIELD]
    covering_changes = reader.documents(edge.source for edge in covering)
    commits: dict[tuple[str, str], dict[str, int]] = {}
    unnamed: dict[str, list[str]] = {subject: [] for subject in subject_paths}
    asked_paths: dict[str, set[str]] = {}
    for row in rows:
        asked_paths.setdefault(row.commit_id, set()).add(row.path)
        if row.change_uuid is None:
            if row.commit_id not in unnamed[row.subject]:
                unnamed[row.subject].append(row.commit_id)
            continue
        commits.setdefault((row.subject, row.change_uuid), {})[row.commit_id] = row.history_order
    covers: set[tuple[str, str]] = set()
    for edge in covering:
        change = covering_changes[edge.source]
        if edge.target is not None and change.document_uuid and change.kind == CHANGE_KIND:
            covers.add((by_document[edge.target], change.document_uuid))
    left_out = set() if migrations else _migration_touches(reader, covering, covering_changes, by_document, set(commits) | covers)
    makings: dict[str, list[Making]] = {subject: [] for subject in subject_paths}
    migrations_left_out: dict[str, list[str]] = {}
    for subject, change_uuid in sorted((set(commits) | covers) - left_out):
        times = commits.get((subject, change_uuid), {})
        ordered = tuple(sorted(times, key=lambda commit: (-times[commit], commit)))
        makings[subject].append(Making(change_uuid, ordered, max(times.values(), default=0), (subject, change_uuid) in covers))
    for listed in makings.values():
        listed.sort(key=lambda making: (-making.newest_order, _reversed(making.change_uuid)))
    every = {making.change_uuid for listed in makings.values() for making in listed}
    held = store.documents_by_uuids(reader.conn, every)
    changes = {change_uuid: documents[0] for change_uuid, documents in held.items() if documents[0].kind == CHANGE_KIND}
    named = store.assumptions_of_commits(reader.conn, {row.commit_id for row in rows})
    rests_on: dict[str, dict[str, str]] = {}
    for row in rows:  # newest first, so the last commit seen holding the path under an Assumption is the first
        for assumption_uuid, paths in named.get(row.commit_id, {}).items():
            if row.path in paths:
                rests_on.setdefault(row.subject, {})[assumption_uuid] = row.commit_id
    for subject, change_uuid in sorted(left_out):
        migrations_left_out.setdefault(subject, []).append(change_uuid)
    return MadeBy(makings, unnamed, changes, asked_paths, rests_on, migrations_left_out)


def _migration_touches(
    reader: Reader,
    covering: list[store.Edge],
    covering_changes: Mapping[int, store.Document],
    by_document: Mapping[int, str],
    pairs: set[tuple[str, str]],
) -> set[tuple[str, str]]:
    """The (subject, Change) pairs where the Change only migrated the subject: it covers the subject's document as
    `migrated` and in no other way, or every document it covers is `migrated` (a migration-only Change). One query."""
    effects: dict[tuple[str, str], set[str]] = {}
    for edge in covering:
        change = covering_changes[edge.source]
        if edge.target is not None and change.document_uuid and change.kind == CHANGE_KIND:
            effects.setdefault((by_document[edge.target], change.document_uuid), set()).add(edge.effect or "")
    migrated_only = {pair for pair, found in effects.items() if found == {MIGRATING_EFFECT}}
    held = store.documents_by_uuids(reader.conn, {change_uuid for _, change_uuid in pairs})
    documents = {found[0].file_id: change_uuid for change_uuid, found in held.items() if found[0].kind == CHANGE_KIND}
    covers_of: dict[str, set[str]] = {}
    for edge in store.outbound_many(reader.conn, documents):
        if edge.relation == COVERS_FIELD:
            covers_of.setdefault(documents[edge.source], set()).add(edge.effect or "")
    migration_only = {change_uuid for change_uuid, found in covers_of.items() if found == {MIGRATING_EFFECT}}
    return {pair for pair in pairs if pair in migrated_only or pair[1] in migration_only}


def assumption_keys(reader: Reader, bundle: Bundle, assumption_uuids: Iterable[str]) -> dict[str, str]:
    """Add an item for each Assumption, its record's where it is held here; returns each one's key in the bundle."""
    wanted = sorted(set(assumption_uuids))
    held = store.documents_by_uuids(reader.conn, wanted)
    documents = [found[0] for found in held.values() if found[0].kind == ASSUMPTION_KIND]
    reader.prime(documents)
    keys: dict[str, str] = {}
    for assumption_uuid in wanted:
        document = next((d for d in documents if d.document_uuid == assumption_uuid), None)
        if document is None:
            keys[assumption_uuid] = f"assumption {assumption_uuid}"
            bundle.add_item(Item(keys[assumption_uuid], f"assumption, {NOT_HELD}", "(no record here)"))
        else:
            keys[assumption_uuid] = label(document)
            bundle.add_item(document_item(reader, document))
    return keys


def add_committed_under(reader: Reader, bundle: Bundle, made: MadeBy) -> None:
    """An edge from each subject to each Assumption it was committed under, with the first commit to hold it there."""
    keys = assumption_keys(reader, bundle, {u for found in made.rests_on.values() for u in found})
    for subject, found in made.rests_on.items():
        for assumption_uuid, commit in sorted(found.items()):
            bundle.add_edge(BundleEdge(subject, COMMITTED_UNDER, keys[assumption_uuid], None, f"since {commit[:COMMIT_KEY_LENGTH]}"))


def _reversed(change_uuid: str) -> str:
    """A sort key that puts later time-ordered UUIDs first."""
    return "".join(chr(0x10FFFF - ord(character)) for character in change_uuid)


def add_before_changes(bundle: Bundle, made: MadeBy, commits: bool = False) -> None:
    """One item for every commit that changed a subject and names no Change (made before trailers, or where Changes are
    not required), with an edge from each such subject: never a Change made up for them. Their hashes, which `read`
    takes, only with `commits`."""
    found_commits = list(dict.fromkeys(commit for found in made.unnamed.values() for commit in found))
    if not found_commits:
        return
    hashes = ", ".join(commit[:COMMIT_KEY_LENGTH] for commit in found_commits)
    bundle.add_item(
        Item(
            BEFORE_CHANGES,
            BEFORE_CHANGES_KIND,
            f"{len(found_commits)} commit(s) naming no Change: made before trailers, or where Changes are not required",
            detail=f"`read <hash>` gives a patch: {hashes}" if commits else "--commits lists their hashes",
        )
    )
    for subject, found in made.unnamed.items():
        if found:
            bundle.add_edge(BundleEdge(subject, MADE_BY, BEFORE_CHANGES, None, f"{len(found)} commit(s)"))


def change_key(change_uuid: str, changes: Mapping[str, store.Document]) -> str:
    document = changes.get(change_uuid)
    return label(document) if document is not None else f"change {change_uuid}"


def history_coverage(reader: Reader, made: MadeBy) -> list[str]:
    commits, trailed = store.history_counts(reader.conn)
    lines = [
        f"Changes come from git history: {commits} commit(s) HEAD reaches are indexed, {trailed} of them naming a Change by "
        "trailer or by the Change record they add; every commit that changed a subject's path, under any name it had, is read."
    ]
    if store.meta(reader.conn, HISTORY_SHALLOW) == "1":
        lines.append("This clone is shallow: commits before its boundary are not read, so older Changes are missing.")
    without = sum(1 for found in made.unnamed.values() if found)
    if without:
        lines.append(f"{without} subject(s) were also changed by commits that name no Change, grouped as the `{BEFORE_CHANGES}` item.")
    migrations = sorted({change for found in made.migrations_left_out.values() for change in found})
    if migrations:
        lines.append(
            f"{len(migrations)} Change(s) that only migrated these files are left out, since a migration's touch carries no "
            "meaning for them: --migrations includes them, and `engine-versions diff <document> <change>` gives what one did."
        )
    missing = sorted({m.change_uuid for found in made.makings.values() for m in found} - set(made.changes))
    if missing:
        lines.append(
            f"Named by a trailer but with no record here ({len(missing)}): {', '.join(missing)}; "
            "the repository that holds each answers for it."
        )
    return lines


# ---------- versions ----------

VersionReader = Callable[[], VersionIndex]


@dataclass
class CoveredVersions:
    """The version each Change gave each document it covers: `v{n}` once it reached the default branch, `v{base}+{tag}` while
    it is open, none for a migration's touch. Read from the version index, opened once and only when needed, in two
    queries however many documents and Changes."""

    open_index: VersionReader
    problem: str | None = None
    _index: VersionIndex | None = None

    def index(self) -> VersionIndex | None:
        if self._index is None and self.problem is None:
            try:
                self._index = self.open_index()
            except HistoryUnavailable as error:
                self.problem = str(error)
        return self._index

    def versions(self, covers: list[tuple[str, str, str]], open_covering: Mapping[str, set[str]]) -> dict[tuple[str, str], str]:
        """For each (Change, document, effect), the version it gave the document. `open_covering` names, for each document, the
        Changes here that cover it, so a pending version's tag is unique among them all."""
        index = self.index()
        if index is None:
            return {}
        found: dict[tuple[str, str], str] = {}
        histories = queries.document_histories(index, {record for _, record, _ in covers})
        merged = versions_store.merged_changes(index.conn, {change for change, _, _ in covers})
        for change, record, effect in covers:
            if effect == MIGRATING_EFFECT:
                continue
            history = histories[record]
            on_line = next((version for version in history.versions() if version.change_uuid == change), None)
            if on_line is not None:
                found[(change, record)] = str(MergedVersion(on_line.number))
            elif change not in merged:
                others = [row.change_uuid for row in history.rows] + sorted(open_covering.get(record, set()))
                found[(change, record)] = str(PendingVersion(history.number_at(), change_tag(change, others)))
        return found


# ---------- a Change's bundle ----------


def document_item(
    reader: Reader, document: store.Document, included: str = LISTED, section: str | None = None, characters: int | None = None
) -> Item:
    key = label(document) + (f" § {section}" if section else "")
    return Item(
        key,
        document.kind or "file",
        document.title,
        document.path,
        section,
        reader.standing(document) or None,
        None,
        document.characters if characters is None else characters,
        None,
        included,
        document.document_uuid,
    )


def _commit_detail(committed_at: int, paths: list[str], sections: Mapping[str, list[str]], asked: set[str] | None) -> str:
    """When a commit was made, and the asked paths among those it changed (`asked`), each Markdown file with the sections
    it altered, with a count of the rest; where no path was asked about, only the count. Never every path."""
    day = datetime.datetime.fromtimestamp(committed_at, tz=datetime.UTC).date().isoformat()
    if not paths:
        return f"{day}; no path of its own"
    shown = [] if asked is None else [path for path in paths if path in asked]
    if not shown:
        return f"{day}; {len(paths)} path(s)"
    named = ", ".join(f"{path} ({'; '.join(sections[path])})" if sections.get(path) else path for path in shown)
    if len(shown) == len(paths):
        return f"{day}; {len(paths)} path(s): {named}"
    return f"{day}; {len(shown)} of {len(paths)} path(s): {named}"


def add_change_bundles(
    reader: Reader,
    root: Path,
    bundle: Bundle,
    change_uuids: Iterable[str],
    changes: Mapping[str, store.Document],
    versions: CoveredVersions,
    migrations: bool = False,
) -> None:
    """Add each Change's bundle: its record, and what it covers, conforms to, relies on and resolves. A Change's `migrated`
    documents are a count, whatever their number, unless `migrations`: a migration touches documents mechanically, so their
    texts say nothing of what it decided. Its commits come only on request (`add_change_commits`). Five queries for every
    Change at once."""
    wanted = list(dict.fromkeys(change_uuids))
    held = [changes[change_uuid] for change_uuid in wanted if change_uuid in changes]
    edges = [edge for edge in store.outbound_many(reader.conn, [d.file_id for d in held]) if edge.relation in CHANGE_RELATIONSHIPS]
    targets = reader.documents(edge.target for edge in edges if edge.target is not None)
    reader.prime([*held, *targets.values()])
    covered = [targets[e.target] for e in edges if e.relation == COVERS_FIELD and e.target is not None]
    open_covering: dict[str, set[str]] = {}
    covering_edges = [edge for edge in store.inbound_many(reader.conn, covered) if edge.relation == COVERS_FIELD]
    covering_documents = reader.documents(edge.source for edge in covering_edges)
    for edge in covering_edges:
        change = covering_documents[edge.source]
        target = targets.get(edge.target) if edge.target is not None else None
        if target is not None and target.document_uuid and change.document_uuid:
            open_covering.setdefault(target.document_uuid, set()).add(change.document_uuid)
    by_file = {document.file_id: document for document in held}
    migrated: dict[int, int] = {}
    for edge in edges:
        if edge.relation == COVERS_FIELD and edge.effect == MIGRATING_EFFECT:
            migrated[edge.source] = migrated.get(edge.source, 0) + 1
    counted = set() if migrations else set(migrated)
    edges = [e for e in edges if not (e.source in counted and e.relation == COVERS_FIELD and e.effect == MIGRATING_EFFECT)]
    covers = [
        (str(by_file[e.source].document_uuid), str(e.raw), str(e.effect or ""))
        for e in edges
        if e.relation == COVERS_FIELD and e.source in by_file
    ]
    given = versions.versions(covers, open_covering) if covers else {}
    for change_uuid in wanted:
        document = changes.get(change_uuid)
        if document is None:
            bundle.add_item(Item(f"change {change_uuid}", f"change, {NOT_HELD}", "(no record here)"))
        elif document.file_id in counted:
            item = document_item(reader, document)
            detail = (
                f"a migration Change: it moved {migrated[document.file_id]} document(s) to a new shape mechanically, counted here, "
                "not listed; their texts need no reading for what it decided; --migrations lists them"
            )
            bundle.add_item(item)
            bundle.items[item.identity] = replace(bundle.items[item.identity], detail=detail)  # whatever text a step kept
        else:
            bundle.add_item(document_item(reader, document))
    for edge in edges:
        change = by_file[edge.source]
        source = label(change)
        target = targets.get(edge.target) if edge.target is not None else None
        if target is None:
            key = f"document {edge.raw}"
            bundle.add_item(Item(key, NOT_HELD, "(no document here holds this UUID)"))
        else:
            key = label(target)
            bundle.add_item(document_item(reader, target))
        relationship = CHANGE_RELATIONSHIPS[edge.relation]
        version: str | None
        note: str | None
        if edge.relation == COVERS_FIELD:
            version = given.get((str(change.document_uuid), edge.raw))
            note = edge.effect or "no effect stated"
        else:
            version, note = edge.version, (f"§ {edge.target_section}" if edge.target_section else None)
        bundle.add_edge(BundleEdge(source, relationship, key, version, note))
    if counted:
        total = sum(migrated[file_id] for file_id in counted)
        bundle.add_coverage(
            [
                f"{len(counted)} migration Change(s) list their {total} migrated document(s) as a count, not one by one: a migration "
                "touches documents mechanically, so their texts say nothing of what it decided; --migrations lists them."
            ]
        )
    if versions.problem:
        bundle.add_coverage([f"Versions of covered documents are not given: {versions.problem}."])
    elif covers:
        bundle.add_coverage(
            [
                "A covered document's version is the one the Change gave it: `v{n}` once the Change reached the default branch, "
                "`v{base}+{tag}` while it is open; a migration's touch has none."
            ]
        )


def add_change_commits(
    reader: Reader,
    root: Path,
    bundle: Bundle,
    change_uuids: Iterable[str],
    changes: Mapping[str, store.Document],
    diffs: bool,
    asked_paths: Mapping[str, set[str]] | None = None,
) -> None:
    """Add each Change's commits, folded under it, with the Assumptions each names; each commit's patch only with
    `diffs`. Where the answer was asked about paths (`asked_paths`: each commit's asked paths), a commit names only those
    it changed, with a count of its others, and one that changed none is marked so the manifest counts it; elsewhere a
    commit gives the count of its paths alone. Four queries for every Change at once, and one `git show`."""
    wanted = list(dict.fromkeys(change_uuids))
    commits = store.commits_of_changes(reader.conn, wanted)
    paths = store.paths_of_commits(reader.conn, [commit.commit_id for commit in commits])
    sections: dict[str, list[store.SectionRow]] = {}
    for row in store.sections_of_commits(reader.conn, [commit.commit_id for commit in commits]):
        sections.setdefault(row.commit_id, []).append(row)
    patches = git_state.commit_patches(root, [commit.commit_id for commit in commits]) if diffs and commits else {}
    resting = store.assumptions_of_commits(reader.conn, [commit.commit_id for commit in commits])
    resting_keys = assumption_keys(reader, bundle, {u for found in resting.values() for u in found}) if resting else {}
    for commit in commits:
        key = commit.commit_id[:COMMIT_KEY_LENGTH]
        patch = (patches or {}).get(commit.commit_id)
        asked = None if asked_paths is None else asked_paths.get(commit.commit_id, set())
        if asked is not None and not asked and not patch:
            bundle.commits_changing_no_asked_path.add(key)
        bundle.add_item(
            Item(
                key,
                COMMIT,
                commit.summary,
                None,
                None,
                None,
                None,
                len(patch) if patch else None,
                _commit_detail(
                    commit.committed_at, paths.get(commit.commit_id, []), labels_by_path(sections.get(commit.commit_id, [])), asked
                ),
                "whole" if patch else LISTED,
            )
        )
        if patch:
            bundle.texts[key] = patch
        bundle.add_edge(
            BundleEdge(
                change_key(commit.change_uuid, changes), COMMIT, key, None, None if commit.named_by == "trailer" else commit.named_by
            )
        )
        for assumption_uuid in sorted(resting.get(commit.commit_id, {})):
            bundle.add_edge(BundleEdge(key, COMMITTED_UNDER, resting_keys[assumption_uuid]))
    if asked_paths is not None and commits:
        bundle.add_coverage(
            [
                "A commit's line names only the asked paths it changed, with a count of its others; a Change's commits that "
                "changed none of them are counted in its heading; `read <hash>` gives a commit's patch."
            ]
        )
    elif commits:
        bundle.add_coverage(["A commit's line gives the count of the paths it changed, never each one; `read <hash>` gives its patch."])
    if diffs and patches is None:
        bundle.add_coverage(["Git could not give the commits' patches."])
