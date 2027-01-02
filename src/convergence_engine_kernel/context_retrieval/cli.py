"""engine-context-retrieval: what a piece of work needs, from one call.

Ask by task: `governs`, `cited-by`, `reach`, `trace` and `gather` answer questions about a document and say how complete
they are. `topic` and `find` are for questions with no subject document. Every command first brings the repository's
index up to date from its files, so its answers match them.
"""

import argparse
import contextlib
import datetime
import io
import os
import re
import sqlite3
import subprocess
import sys
from collections.abc import Callable, Generator
from contextvars import ContextVar
from dataclasses import replace
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.context_retrieval import (
    bundles,
    call_log,
    git_state,
    ratified_texts,
    recipes,
    relations,
    render,
    since_cited,
    store,
    text_budget,
    version_texts,
    withholding,
)
from convergence_engine_kernel.context_retrieval.answers import Answer
from convergence_engine_kernel.context_retrieval.files import ANSWERS_DIRECTORY, index_directory
from convergence_engine_kernel.context_retrieval.index import OpenIndex, open_current_index, project_directories_listed
from convergence_engine_kernel.context_retrieval.stems import query_words
from convergence_engine_kernel.document_kinds import DocumentLocator
from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.group_configuration.reading import is_workspace_repository
from convergence_engine_kernel.kernel_data import pinned_kernel_commit
from convergence_engine_kernel.lint.changes import changed_paths
from convergence_engine_kernel.modules.loading import kinds_in_force, session_text
from convergence_engine_kernel.review.git import default_branch
from convergence_engine_kernel.versions import history
from convergence_engine_kernel.versions.history import HistoryUnavailable
from convergence_engine_kernel.versions.index import refresh as refresh_version_index
from convergence_engine_kernel.versions.text_diffs import unified_diff

LONG_OUTPUT_LINES = 100
_ANSWERS_TO_FILE: ContextVar[bool] = ContextVar("answers_to_file", default=True)
WHOLE_FILE_LIMIT = 12_000
PREVIEW_LINES = 40
EXIT_NOT_FOUND = 1
EXIT_ERROR = 2


def repository_root(start: Path) -> Path:
    completed = subprocess.run(["git", "-C", str(start), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False)
    return Path(completed.stdout.strip()) if completed.returncode == 0 else start


def _reader(index: OpenIndex, faded_sources_shown: bool = False) -> relations.Reader:
    return relations.Reader(
        index.conn, index.catalog, index.declared_by_module, faded_sources_shown=faded_sources_shown, withheld=index.withheld_sources
    )


def _deliver(
    root: Path,
    command: str,
    subject: str,
    text: str,
    paths: list[str],
    to_file_when_long: bool,
    session: str | None = None,
    delivered: dict[str, str] | None = None,
    budget: call_log.BudgetUse | None = None,
    listed: list[str] | None = None,
) -> None:
    """Print the answer; a long topic set goes to a file, with its head and the file's path printed, except for a model-run
    check, whose answer is checked whole before it is printed."""
    call_log.append_call(root, command, subject, paths, len(text), session=session, delivered=delivered, budget=budget, listed=listed)
    lines = text.splitlines()
    if not to_file_when_long or not _ANSWERS_TO_FILE.get() or len(lines) <= LONG_OUTPUT_LINES:
        print(text, end="")
        return
    name = re.sub(r"[^a-z0-9]+", "-", subject.lower()).strip("-")[:60] or "answer"
    path = index_directory(root) / ANSWERS_DIRECTORY / f"{command}-{name}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    coverage = lines[next((i for i, line in enumerate(lines) if line.startswith("Coverage")), len(lines)) :]
    print(
        "\n".join(
            [
                *lines[:PREVIEW_LINES],
                "",
                f"... {len(lines)} lines in all; the whole set is in {path}. Read it before concluding anything is missing.",
                "",
                *coverage,
            ]
        )
    )


def _report_missing(missing: list[str]) -> None:
    for subject in missing:
        print(f"no document, UUID or path matches `{subject}`; try: engine-context-retrieval find {subject}", file=sys.stderr)


def _resolved(reader: relations.Reader, subjects: list[str]) -> tuple[list[store.Document], list[str]]:
    """The documents the subjects name, each once, in the order named; and the subjects that name nothing."""
    found = relations.resolve_subjects(reader, subjects)
    documents = list({d.file_id: d for subject in subjects for d in found[subject]}.values())
    return documents, [subject for subject in subjects if not found[subject]]


def _answer_command(
    index: OpenIndex, args: argparse.Namespace, build: Callable[[relations.Reader, list[store.Document]], dict[int, Answer]]
) -> int:
    """One subject: its answer, as it has always read. Several: one normalized answer, each member once. A source that is
    not current is left out unless asked for (`--with-faded-sources`) or named as a subject."""
    reader = _reader(index, args.with_faded_sources)
    subjects: list[str] = args.subject
    documents, missing = _resolved(reader, subjects)
    unknown_ids = [s.strip("`") for s in missing if args.command == "cited-by" and ":" in s]
    missing = [s for s in missing if s.strip("`") not in unknown_ids]
    named_paths = [d.path for d in documents]
    answers = reader.without_faded_sources_many(build(reader, documents) if documents else {}, named_paths)
    by_id = relations.cited_by_ids(reader, unknown_ids) if unknown_ids else {}
    named = [(relations.label(d), answers[d.file_id]) for d in documents] + list(by_id.items())
    if len(subjects) == 1:
        for _, answer in named:
            paths = [p for d in documents for p in [d.path]] + answer.paths
            _deliver(index.root, args.command, subjects[0], render.render_answer(reader, answer), paths, False)
        _report_missing(missing)
        if by_id and not documents:
            return 0 if any(answer.members for answer in by_id.values()) else EXIT_NOT_FOUND
        return EXIT_NOT_FOUND if missing else 0
    if named:
        bundle = render.answers_bundle(reader, f"{args.command} for {len(subjects)} subject(s)", named)
        if missing:
            bundle.add_coverage([f"Named nothing here ({len(missing)}): {', '.join(missing)}."])
        paths = [d.path for d in documents] + [path for _, answer in named for path in answer.paths]
        _deliver(index.root, args.command, " ".join(subjects), bundles.render_manifest(bundle), paths, False)
    _report_missing(missing)
    return EXIT_NOT_FOUND if missing or not named else 0


def run_governs(index: OpenIndex, args: argparse.Namespace) -> int:
    return _answer_command(index, args, relations.governs_many)


def run_cited_by(index: OpenIndex, args: argparse.Namespace) -> int:
    return _answer_command(index, args, relations.cited_by_many)


def run_reach(index: OpenIndex, args: argparse.Namespace) -> int:
    return _answer_command(index, args, relations.reach_many)


def run_trace(index: OpenIndex, args: argparse.Namespace) -> int:
    return _answer_command(
        index,
        args,
        lambda reader, documents: relations.trace_many(
            reader, documents, args.depth, tuple(args.within), args.through_indexes, tuple(dict.fromkeys(args.follow))
        ),
    )


def run_topic(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index, args.with_faded_sources)
    found = relations.topic(reader, args.query, args.depth, args.seeds, args.deeper_siblings)
    reader.without_faded_sources(found.answer)
    _deliver(index.root, "topic", args.query, render.render_answer(reader, found.answer), found.answer.paths, True)
    return 0 if found.answer.members else EXIT_NOT_FOUND


def run_find(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index, args.with_faded_sources)
    found = [(document, hit) for document, hit in relations.find(reader, args.query) if document.path not in reader.withheld]
    faded = reader.faded(document for document, _ in found)
    found = [(document, hit) for document, hit in found if document.path not in faded]
    words = query_words(args.query)
    text = render.render_find(reader, index.root, args.query, words, found, args.page)
    if faded:
        text = text.rstrip("\n") + "\n" + relations.faded_sources_note(len(faded)) + "\n"
    shown = found[(args.page - 1) * render.FIND_PAGE : args.page * render.FIND_PAGE]
    _deliver(index.root, "find", args.query, text, [document.path for document, _ in shown], False)
    return 0 if found else EXIT_NOT_FOUND


def run_show(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index)
    documents, missing = _resolved(reader, args.subject)
    if documents:
        text = render.render_show_many(reader, documents, index.root)
        _deliver(index.root, "show", " ".join(args.subject), text, [d.path for d in documents], False)
    _report_missing(missing)
    return EXIT_NOT_FOUND if missing else 0


COMMIT_KEY = re.compile(r"^[0-9a-f]{7,64}$")
RATIFIED = "ratified"  # how an answer names a part's last ratified text


def _versions_asked(
    reader: relations.Reader, subjects: list[str], plain: list[store.Document]
) -> tuple[list[version_texts.VersionsAsked], list[str]]:
    """Each document some subject names at a version, with every version asked and whether its current text is asked too
    (the document named without a version among `plain`); and the versioned subjects that name nothing."""
    versioned = {subject: found for subject in subjects if (found := version_texts.split_versioned(subject))}
    resolved = relations.resolve_subjects(reader, [record for record, _ in versioned.values()])
    asked: dict[int, tuple[store.Document, list[str]]] = {}
    missing = []
    for subject, (record, version) in versioned.items():
        documents = resolved[record]
        if not documents or not documents[0].document_uuid:
            missing.append(subject)
            continue
        entry = asked.setdefault(documents[0].file_id, (documents[0], []))
        if version not in entry[1]:
            entry[1].append(version)
    current = {document.file_id for document in plain}
    return [version_texts.VersionsAsked(d, tuple(v), d.file_id in current) for d, v in asked.values()], missing


def _version_blocks(
    versions: list[version_texts.VersionText], known: dict[str, str], delivered: dict[str, str], already: list[str]
) -> tuple[list[str], list[str]]:
    """Each version's block, the base whole and the rest as diffs; and why any version has no text."""
    blocks: list[str] = []
    problems: list[str] = []
    for found in versions:
        if found.text is None:
            problems.append(f"{found.key}: {found.problem}")
            continue
        digest = call_log.text_digest(found.text)
        if known.get(found.identity) == digest:
            already.append(found.key)
            continue
        delivered[found.identity] = digest
        attributes = f'key="{found.key}" uuid="{found.document.document_uuid}" path="{found.document.path}" version="{found.version}"'
        attributes += f' diff-from="{found.diff_from}"' if found.diff_from else ""
        blocks += [f"<context-item {attributes}>", found.text.rstrip(), "</context-item>", ""]
    return blocks, problems


def _ratified_block(
    root: Path,
    document: store.Document,
    part: str | None,
    key: str,
    known: dict[str, str],
    delivered: dict[str, str],
    already: list[str],
    unratified: list[str],
) -> list[str]:
    """The part's last ratified text, as a diff to its latest text; or why it has none, added to `unratified`."""
    found = ratified_texts.last_ratified(root, document.path, part)
    if isinstance(found, ratified_texts.NoRatifiedText):
        unratified.append(f"{key}: {found.detail}")
        return []
    latest = ratified_texts.part_text((root / document.path).read_text(encoding="utf-8"), part) or ""
    ratified_key = f"{key}@{RATIFIED}"
    diff = unified_diff(found.text, latest, ratified_key, key) or "unchanged: the latest text is the text last ratified\n"
    identity = (document.document_uuid or document.path) + (f" § {part}" if part else "") + f"@{RATIFIED}"
    digest = call_log.text_digest(diff)
    if known.get(identity) == digest:
        already.append(ratified_key)
        return []
    delivered[identity] = digest
    attributes = f'key="{ratified_key}" path="{document.path}" ratified-at="{found.commit}" diff-to="{key}"'
    return [f"<context-item {attributes}>", diff.rstrip(), "</context-item>", ""]


def run_read(index: OpenIndex, args: argparse.Namespace) -> int:
    """One subject: its text, or its outline when long. Several: each one's text once, in one answer. A commit's hash
    gives its patch. A document named at versions (`kind:slug@v2`) gives one text whole and the rest as diffs from it. With
    --known, an item the session already holds unchanged is named, not repeated."""
    reader = _reader(index)
    subjects: list[str] = args.subject
    unversioned = [subject for subject in subjects if version_texts.split_versioned(subject) is None]
    documents, missing = _resolved(reader, unversioned)
    if args.against and len(unversioned) == len(subjects):
        print("engine-context-retrieval: --against compares versions: name a document at a version (`kind:slug@v2`)", file=sys.stderr)
        return EXIT_ERROR
    asked, missing_versioned = _versions_asked(reader, subjects, documents) if len(unversioned) < len(subjects) else ([], [])
    commits = store.commits_by_prefixes(index.conn, [s for s in missing if COMMIT_KEY.match(s)])
    commit_ids = {s: found[0][0] for s, found in commits.items() if len(found) == 1}
    missing = [s for s in missing if s not in commit_ids] + missing_versioned
    known = call_log.delivered_in_session(index.root, args.known) if args.known else {}
    if len(subjects) == 1 and documents and not args.known and not args.ratified:
        document = documents[0]
        applied = session_text(index.root, document.path, project_directories_listed(index.root))
        text, ok = render.render_read(index.root, reader, document, args.section, WHOLE_FILE_LIMIT, applied)
        _deliver(index.root, "read", subjects[0], text, [document.path], False)
        return 0 if ok else EXIT_NOT_FOUND
    in_versions = {request.document.file_id for request in asked}
    sections_of = store.sections_of_many(index.conn, [d.file_id for d in documents])
    projects = project_directories_listed(index.root)
    reader.prime(documents)
    found = relations.resolve_subjects(reader, unversioned)
    blocks: list[str] = []
    delivered: dict[str, str] = {}
    already: list[str] = []
    unratified: list[str] = []
    ok = True
    for subject in unversioned:
        for document in found.get(subject, []):
            if document.file_id in in_versions:
                continue  # its current text is the latest of the versions asked, given with them
            section = args.section or (subject.partition(relations.DECLARATION_SECTION_SEPARATOR)[2].strip() or None)
            key = relations.label(document) + (f" § {section}" if section else "")
            identity = (document.document_uuid or document.path) + (f" § {section}" if section else "")
            applied = session_text(index.root, document.path, projects)
            # Asked for by name, among others or against a session: its whole text, never an outline.
            text, read_ok = render.render_read(
                index.root, reader, document, section, sys.maxsize, applied, sections_of.get(document.file_id, [])
            )
            ok = ok and read_ok
            if not read_ok:
                blocks += [text, ""]
                continue
            digest = call_log.text_digest(text.partition("\n")[2])
            if identity in delivered:
                continue
            if known.get(identity) == digest:
                already.append(key)
                continue
            delivered[identity] = digest
            blocks += [f'<context-item key="{key}" path="{document.path}">', text.rstrip(), "</context-item>", ""]
            if args.ratified:
                part = render.matching_sections(sections_of.get(document.file_id, []), section)[0].heading if section else None
                blocks += _ratified_block(index.root, document, part, key, known, delivered, already, unratified)
    versions = version_texts.version_texts(index.root, asked, lambda: refresh_version_index(index.root), args.against, args.whole_versions)
    version_blocks, version_problems = _version_blocks(versions, known, delivered, already)
    blocks += version_blocks
    ok = ok and not version_problems
    patches = git_state.commit_patches(index.root, list(commit_ids.values())) or {}
    for subject, commit_id in commit_ids.items():
        patch = patches.get(commit_id, "")
        digest = call_log.text_digest(patch)
        if known.get(subject) == digest:
            already.append(subject)
            continue
        delivered[subject] = digest
        blocks += [f'<context-item key="{subject}" commit="{commit_id}">', patch.rstrip(), "</context-item>", ""]
    lines = [f"# Read: {len(delivered)} item(s) with their text"]
    if versions and not args.whole_versions:
        lines.append(
            "Versions of a document: one is given whole, each other as a diff from it (`diff-from`); --whole-versions gives each whole."
        )
    if already:
        lines.append(f"Already delivered in session {args.known}, unchanged, not repeated ({len(already)}): {', '.join(already)}.")
    if args.ratified:
        lines.append("Last ratified texts: each a diff from the text ratified to the latest (`diff-to`), or unchanged.")
    if unratified:
        lines.append(f"No ratified text ({len(unratified)}): {'; '.join(unratified)}.")
    if version_problems:
        lines.append(f"Versions with no text here ({len(version_problems)}): {'; '.join(version_problems)}.")
    if missing:
        lines.append(f"Named nothing here ({len(missing)}): {', '.join(missing)}.")
    text = "\n".join(lines) + "\n\n" + "\n".join(blocks)
    paths = [d.path for d in documents] + [request.document.path for request in asked]
    _deliver(index.root, "read", " ".join(subjects), text, paths, False, args.known, delivered)
    _report_missing(missing)
    return EXIT_NOT_FOUND if missing or not ok else 0


SINCE_CITED_DESCRIPTION = """\
For each reference object in the subject's front matter that cites a living document, it gives:

- a unified diff from the text at the version the citation names, `v{n}`, to the current text, or "unchanged". The
  cited text is that version's state: the n-th commit on the default branch's first-parent line that changed the
 document's text, whether or not a Change made it (guideline:versioning § Citations);
- the current text, this checkout's file;
- the Changes between, from the version index: each Change covering the document that reached the default branch after
  the cited version, with its UUID, title, the commit where it reached the branch, and its effect marked altering or
  correcting (any other effect by its own name). An edit in this checkout not yet merged shows in the diff with no
  Change listed.

A migration carries no meaning for a reader, so the migrations between are left out of the Changes and each diff hunk
only they made (every line it removes a migration removed, every line it adds a migration added) is left out of the
diff, both counted; --migrations gives them, and `engine-versions diff <document> <change>` one migration's own diff.

The cited text is not repeated whole: the diff gives what changed, and `read <document>@<version>` gives it whole. Each
document's current text is given once in the answer; with --known, one the session already holds unchanged is named, not
repeated, so the answer is the diffs and the Changes.

Where there is no version to compare, it says why and gives the current text alone: the citation names no version;
the version is pending (`v{base}+{tag}`, whose Change is not yet on the default branch); or it is not resolvable (a
number the document never had, or a file git cannot find there). A sealed record gets no view, since its text never
changes; a document held by a workspace or another repository is left to its holder. A document of the pinned kernel is
read in the kernel's history when --kernel-clone names a local clone holding the pinned commit: its Changes up to that
commit, its current text the pinned one. A living document cited by a plain ID, in the body or in a front-matter field,
is listed as naming no version, without its text.
Where history is missing (a shallow clone), it fails closed and names the command to run, as engine-versions does.
"""


def kernel_history(index: OpenIndex, clone: Path | None, pinned_commit: str | None) -> since_cited.KernelHistory | None:
    """The pinned kernel's history, read in a local clone of the kernel, when the index holds the pinned kernel's documents,
    a clone is given and the installer recorded the commit it was built from. Fails loud when the clone lacks that commit."""
    if clone is None or index.pinned_kernel is None:
        return None
    if pinned_commit is None:
        raise KernelError("the installed kernel records no commit it was built from, so its history cannot be read")
    if history.resolve_commit(clone, pinned_commit) is None:
        raise KernelError(f"{clone} does not hold the pinned kernel commit {pinned_commit}: fetch it there")
    resolved = clone.resolve()
    return since_cited.KernelHistory(_kernel_prefix(index) or "", resolved, lambda: refresh_version_index(resolved, pinned_commit))


def _kernel_prefix(index: OpenIndex) -> str | None:
    if index.pinned_kernel is None:
        return None
    return Path(os.path.relpath(index.pinned_kernel.resolve(), index.root.resolve())).as_posix()


def _since_cited(
    index: OpenIndex, reader: relations.Reader, subject: store.Document, fields: tuple[str, ...], clone: Path | None
) -> since_cited.SinceCited:
    kernel = kernel_history(index, clone, pinned_kernel_commit())
    return since_cited.since_cited(
        reader, index.root, subject, fields, lambda: refresh_version_index(index.root), kernel, _kernel_prefix(index)
    )


def _since_cited_many(
    index: OpenIndex,
    reader: relations.Reader,
    subjects: list[store.Document],
    fields: tuple[str, ...],
    clone: Path | None,
    migrations: bool = False,
) -> since_cited.SinceCitedMany:
    kernel = kernel_history(index, clone, pinned_kernel_commit())
    return since_cited.since_cited_many(
        reader, index.root, subjects, fields, lambda: refresh_version_index(index.root), kernel, _kernel_prefix(index), migrations
    )


def _render_since_cited(
    reader: relations.Reader,
    documents: list[store.Document],
    found: since_cited.SinceCitedMany,
    fields: tuple[str, ...],
    current: render.CurrentTexts,
) -> str:
    if len(documents) == 1:
        return render.render_since_cited(reader, documents[0], found.of(documents[0]), fields, current)
    return render.render_since_cited_many(reader, documents, found, fields, current)


def run_since_cited(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index)
    fields = tuple(dict.fromkeys(args.field))
    relations.require_link_fields(reader, fields)
    documents, missing = _resolved(reader, args.subject)
    if len(args.subject) == 1:
        documents = documents[:1]
    if not documents:
        _report_missing(missing)
        return EXIT_NOT_FOUND
    found = _since_cited_many(index, reader, documents, fields, args.kernel_clone, args.migrations)
    known = call_log.delivered_in_session(index.root, args.known) if args.known else {}
    current = render.CurrentTexts(known, args.known)
    text = _render_since_cited(reader, documents, found, fields, current)
    views = [view for views in found.by_subject.values() for view in views]
    paths = [d.path for d in documents] + [view.target.path for view in views if view.target]
    _deliver(index.root, "since-cited", " ".join(args.subject), text, paths, False, args.known, current.delivered)
    _report_missing(missing)
    return EXIT_NOT_FOUND if missing or not views else 0


def run_gather(index: OpenIndex, args: argparse.Namespace) -> int:
    reader = _reader(index, args.with_faded_sources)
    recipe = recipes.find_recipe(recipes.load_recipes(index.root), args.recipe)
    known = call_log.delivered_in_session(index.root, args.known) if args.known else {}
    listed_before = call_log.listed_in_session(index.root, args.known) if args.known else set()
    budget = text_budget.read_text_budget(index.root) if recipe.item_set == recipes.DECIDED and not (args.text or args.manifest) else None
    options = recipes.GatherOptions(
        text=args.text,
        budget_tokens=budget.tokens if budget else None,
        commits=args.commits,
        diffs=args.diffs,
        migrations=args.migrations,
        known=known,
    )
    rows_budget = None if args.all_rows else text_budget.read_manifest_budget(index.root)
    rows_tokens = rows_budget.tokens if rows_budget else None
    rows_named = text_budget.budget_named(rows_budget, text_budget.MANIFEST_BUDGET_KEY) if rows_budget else None
    gathered = recipes.gather(reader, index.root, recipe, list(args.subject), options)
    if not gathered.bundle.items and gathered.missing:
        print(f"recipe {recipe.name} expects {recipe.subject}; nothing matches `{' '.join(gathered.missing)}`", file=sys.stderr)
        return EXIT_NOT_FOUND
    if budget is not None and gathered.tiers is not None:
        gathered.bundle.notes.append(_budget_note(recipe, budget, gathered.tiers))
    text = bundles.render_bundle(gathered.bundle, listed_before, rows_tokens, rows_named)
    paths = [item.path for item in gathered.bundle.items.values() if item.path]
    delivered = dict(gathered.delivered)
    if args.since_cited and gathered.subjects:
        found = _since_cited_many(index, reader, gathered.subjects, (), args.kernel_clone, args.migrations)
        current = render.CurrentTexts(known, args.known, dict(gathered.delivered))
        text += "\n" + _render_since_cited(reader, gathered.subjects, found, (), current)
        delivered |= current.delivered
        paths += [
            view.target.path for views in found.by_subject.values() for view in views if view.target and view.target.path not in paths
        ]
    use = _budget_use(recipe, budget, gathered.tiers, gathered) if budget is not None and gathered.tiers is not None else None
    listed = bundles.listed_rows(gathered.bundle, listed_before, rows_tokens) if args.known else None
    _deliver(index.root, "gather", f"{recipe.name} {' '.join(args.subject)}", text, paths, False, args.known, delivered, use, listed)
    _report_missing(gathered.missing)
    return EXIT_NOT_FOUND if gathered.missing else 0


def _budget_note(recipe: recipes.Recipe, budget: text_budget.TextBudget, tiers: text_budget.TiersGiven) -> str:
    """What the budget gave, and where it was set."""
    budget_named = f"the budget of {budget.tokens:,} tokens ({text_budget.BUDGET_KEY}, {budget.defined_in}"
    budget_named += f": {budget.unresolved})" if budget.unresolved else ")"
    if len(tiers.tiers) == tiers.tiers_total:
        return f"Recipe {recipe.name} is a decided set: every text its steps take is below, within {budget_named}."
    if not tiers.tiers:
        return f"Recipe {recipe.name} is a decided set, but its first step's texts exceed {budget_named}: every text is listed."
    return (
        f"Recipe {recipe.name} is a decided set: the texts of its first {len(tiers.tiers)} of {tiers.tiers_total} steps that "
        f"take texts are below, within {budget_named}; the rest are listed."
    )


def _budget_use(
    recipe: recipes.Recipe, budget: text_budget.TextBudget, tiers: text_budget.TiersGiven, gathered: recipes.Gathered
) -> call_log.BudgetUse:
    """What the call log keeps of a budgeted call, to tell whether the budget is right."""
    given = set(gathered.delivered)
    withheld = sorted(
        item.key
        for identity, item in gathered.bundle.items.items()
        if item.included != bundles.LISTED and identity not in given and identity not in gathered.bundle.known
    )
    return call_log.BudgetUse(recipe.item_set, budget.tokens, tiers.texts_tokens, tiers.given_tokens, tuple(withheld))


def run_recipes(index: OpenIndex, args: argparse.Namespace) -> int:
    for recipe in recipes.load_recipes(index.root).values():
        print(f"{recipe.name}\t<{recipe.subject}>\t{recipe.item_set}\t{recipe.description}")
    return 0


def run_sql(index: OpenIndex, args: argparse.Namespace) -> int:
    names, rows = store.fetch(index.conn, args.query)
    print("\t".join(names))
    for row in rows:
        print("\t".join("" if value is None else str(value) for value in row))
    return 0


ASSUMPTION_CITED_AS = "assumption"
STATUS_WORDS = {"A": "added", "M": "changed", "D": "removed", "R": "renamed", "C": "copied", "T": "changed"}


def run_assumptions_since(index: OpenIndex, args: argparse.Namespace) -> int:
    """The Assumptions added, changed or removed since the commit a member was last shown, else since the branch left the
    default branch: what a member asked to look again is told. Stores nothing."""
    since = args.since or _branch_start(index.root)
    if since is None or not git_state.commit_exists(index.root, since):
        print(f"`{since or 'the default branch'}` names no commit here; give the commit the member was last shown", file=sys.stderr)
        return EXIT_ERROR
    statuses = git_state.statuses_between(index.root, since, "HEAD") or []
    reader, kinds = _reader(index), kinds_in_force(index.root)
    present = store.documents_by_paths(index.conn, [path for _, path in statuses])
    lines = []
    for status, path in statuses:
        if _located_kind(kinds, path) != ASSUMPTION_CITED_AS:
            continue
        document = present.get(path)
        if document is not None:
            lines.append(f"{STATUS_WORDS.get(status, status)} | {path} | {document.title} | {reader.standing(document) or '-'}")
        else:
            lines.append(f"removed | {path}")
    print(f"Assumptions changed since {since[:12]}: {len(lines)}.")
    print("\n".join(lines))
    return 0


def _located_kind(kinds: DocumentLocator, path: str) -> str | None:
    located = kinds.locate(PurePosixPath(path))
    return located.kind.cited_as if located is not None else None


def _branch_start(root: Path) -> str | None:
    branch = default_branch(root)
    if branch is None:
        return None
    completed = subprocess.run(["git", "-C", str(root), "merge-base", branch, "HEAD"], capture_output=True, text=True, check=False)
    return completed.stdout.strip() or None


def run_misses(index: OpenIndex, args: argparse.Namespace) -> int:
    """What a change touched that no call gave, since a time: the miss log beside the run log."""
    since = datetime.datetime.fromisoformat(args.since)
    since = since if since.tzinfo else since.replace(tzinfo=datetime.UTC)
    calls = call_log.calls_since(index.root, since)
    changed = changed_paths(index.root, args.base)
    if changed is None:
        print(f"`{args.base}` does not resolve to a commit", file=sys.stderr)
        return EXIT_ERROR
    missed = call_log.misses(changed, calls)
    print(f"Calls since {since.isoformat()}: {len(calls)}; characters returned: {sum(c.characters for c in calls)}.")
    print(f"Files changed since {args.base}: {len(changed)}; given by no call: {len(missed)}.")
    print("\n".join(f"- {path}" for path in missed))
    return 0


COMMANDS: dict[str, Callable[[OpenIndex, argparse.Namespace], int]] = {
    "governs": run_governs,
    "cited-by": run_cited_by,
    "reach": run_reach,
    "trace": run_trace,
    "gather": run_gather,
    "topic": run_topic,
    "find": run_find,
    "show": run_show,
    "since-cited": run_since_cited,
    "read": run_read,
    "recipes": run_recipes,
    "run-sql": run_sql,
    "misses": run_misses,
    "assumptions-since": run_assumptions_since,
}


KNOWN_HELP = (
    "a name for this session, chosen by the caller (one per conversation, such as a UUID minted at its start): an item "
    "whose text a call naming it already delivered, unchanged, is named by ID only, and on gather a manifest row it already "
    "listed, unchanged, is left out; this call's deliveries and rows are logged under it"
)


MIGRATIONS_HELP = (
    "include what only migrated a document, left out by default since it carries no meaning: Changes that only migrated a "
    "subject, a Change's migrated documents one by one, and in a since-cited view the migrations between and the diff hunks "
    "only they made (`engine-versions diff <document> <change>` gives one migration's diff)"
)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="engine-context-retrieval", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", help="the repository to answer over (default: the git repository holding the current directory)")
    p.add_argument(
        withholding.MODEL_RUN_CHECK_OPTION,
        action="store_true",
        help="answer for a model-run check, such as a review-battery reviewer: every workspace source is left out, and an "
        "answer that would still carry one's text is refused, as run-sql is where one is held",
    )
    p.add_argument(
        relations.FADED_SOURCES_OPTION,
        action="store_true",
        help="keep the sources that are not current (superseded or discarded) in governs, cited-by, reach, trace, gather, topic "
        "and find, which leave them out by default; a source named as a subject, and show and read, always give it",
    )
    sub = p.add_subparsers(dest="command", required=True)
    subject_help = "document IDs (`kind:slug`), former IDs, UUIDs or paths: one, or many in one call, answered together with each item once"
    for name, description in (
        ("governs", "everything that governs a file, in three tiers, with what each tier is certain of"),
        ("cited-by", "every file that cites it: by link, ID, UUID, path or title; holds what `grep -F` finds"),
        ("reach", "what a change to it may reach: what it governs and checks, its later records, what cites it"),
    ):
        sub.add_parser(name, help=description).add_argument("subject", nargs="+", help=subject_help)
    trace = sub.add_parser("trace", help="files reached by following citations outward, as far as a stopping rule you state")
    trace.add_argument("subject", nargs="+", help=subject_help)
    trace.add_argument("--depth", type=int, help="how many citation steps to follow")
    trace.add_argument("--within", action="append", default=[], help="follow only into paths matching this glob (repeatable)")
    trace.add_argument("--through-indexes", action="store_true", help="also follow registry, README and CLAUDE files")
    trace.add_argument(
        "--follow",
        action="append",
        default=[],
        metavar="FIELD",
        help="follow only the links held in this typed field, such as serves_screens, to their end (repeatable)",
    )
    gather = sub.add_parser(
        "gather",
        help="one bundle of what a kind of work needs (see `recipes`): a manifest of edges and items, each item once",
    )
    gather.add_argument("recipe")
    gather.add_argument("subject", nargs="+", help="what the recipe takes (see `recipes`): one, or many in one call")
    texts = gather.add_mutually_exclusive_group()
    texts.add_argument(
        "--text", action="store_true", help="include the text of every item a step takes whole or by section, whatever the budget"
    )
    texts.add_argument(
        "--manifest", action="store_true", help="give the manifest alone, even for a recipe whose set is decided (see `recipes`)"
    )
    gather.add_argument("--commits", action="store_true", help="fold each Change's commits under it (off by default: it costs tokens)")
    gather.add_argument("--diffs", action="store_true", help="include each commit's patch, and so the commits (off by default)")
    gather.add_argument("--migrations", action="store_true", help=MIGRATIONS_HELP)
    gather.add_argument(
        "--all-rows",
        action="store_true",
        help="list every manifest row, past the manifest budget (advanced.context_manifest_budget_tokens) too",
    )
    gather.add_argument("--known", metavar="SESSION", help=KNOWN_HELP)
    gather.add_argument(
        "--since-cited",
        action="store_true",
        help="also the since-cited view of the subject's citations, in the same answer (off by default: it costs tokens)",
    )
    gather.add_argument(
        "--kernel-clone",
        type=Path,
        metavar="PATH",
        help="a local clone of the kernel holding the pinned commit, to read the history of the kernel's documents it cites",
    )

    topic = sub.add_parser(
        "topic", help="a candidate set for a subject in words with no document: never complete, always says what it covered"
    )
    topic.add_argument("query")
    topic.add_argument("--depth", type=int, default=relations.TOPIC_DEPTH, help="BM25 ranks listed (default 200)")
    topic.add_argument("--seeds", type=int, default=relations.TOPIC_SEEDS, help="best hits whose links and considerations are added")
    topic.add_argument("--deeper-siblings", action="store_true", help="also files in subfolders of the seeds' considerations")
    find = sub.add_parser("find", help="every file holding a word, best first, 100 to a page with a count of the rest")
    find.add_argument("query")
    find.add_argument("--page", type=int, default=1)
    sub.add_parser("show", help="a file's identity, standing and every link in and out").add_argument(
        "subject", nargs="+", help=subject_help
    )
    read = sub.add_parser("read", help="a file's text, or one section of it; many items' texts in one answer, each once")
    read.add_argument(
        "subject",
        nargs="+",
        help=subject_help + "; also a manifest's item keys, a commit's hash among them, and a document at a version (`kind:slug@v2`)",
    )
    read.add_argument("--section", help="a heading, or part of one")
    read.add_argument(
        "--against",
        metavar="VERSION",
        help="the version of each document named at versions that the others are diffed from (default: its current text when "
        "named without a version, else the newest version named)",
    )
    read.add_argument(
        "--whole-versions", action="store_true", help="give each version of a document named at versions whole, not as a diff"
    )
    read.add_argument("--known", metavar="SESSION", help=KNOWN_HELP)
    read.add_argument(
        "--ratified",
        action="store_true",
        help="also each part's last ratified text (the --section, else the whole file), as a diff to its latest: read on the "
        "default branch where every Decision backing that part was ratified",
    )
    cited = sub.add_parser(
        "since-cited",
        help="for each living document it cites: the text at the version cited, the current text, the diff and the Changes between",
        description=SINCE_CITED_DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    cited.add_argument("subject", nargs="+", help=subject_help)
    cited.add_argument("--field", action="append", default=[], metavar="FIELD", help="only the citations in this field (repeatable)")
    cited.add_argument("--known", metavar="SESSION", help=KNOWN_HELP)
    cited.add_argument("--migrations", action="store_true", help=MIGRATIONS_HELP)
    cited.add_argument(
        "--kernel-clone",
        type=Path,
        metavar="PATH",
        help="a local clone of the kernel holding the pinned commit, to read the history of the kernel's documents it cites",
    )

    sub.add_parser("recipes", help="the recipes `gather` takes")
    sql = sub.add_parser("run-sql", help="read-only SQL over the index's tables")
    sql.add_argument("query")
    misses = sub.add_parser("misses", help="files changed since a commit that no call since a time gave")
    misses.add_argument("--since", required=True, help="an ISO time, such as when the session began")
    misses.add_argument("--base", default="HEAD", help="the commit the change started from (default HEAD)")
    since = sub.add_parser("assumptions-since", help="the Assumptions added, changed or removed since a commit a member was last shown")
    since.add_argument("since", nargs="?", help="the commit the member was last shown (default: where the branch left the default branch)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    root = Path(args.root).resolve() if args.root else repository_root(Path.cwd())
    try:
        index = open_current_index(root)
    except (store.SQLiteTooOld, sqlite3.Error, KernelError) as error:
        print(f"engine-context-retrieval: {error}", file=sys.stderr)
        return EXIT_ERROR
    try:
        if args.for_model_run_check:
            return _answer_for_model_run_check(index, args)
        return COMMANDS[args.command](index, args)
    except (recipes.RecipeError, relations.StoppingRuleMissing, sqlite3.Error, ValueError, HistoryUnavailable) as error:
        print(f"engine-context-retrieval: {error}", file=sys.stderr)
        return EXIT_ERROR
    finally:
        index.conn.close()


@contextlib.contextmanager
def _answers_never_to_file() -> Generator[None]:
    token = _ANSWERS_TO_FILE.set(False)
    try:
        yield
    finally:
        _ANSWERS_TO_FILE.reset(token)


def _answer_for_model_run_check(index: OpenIndex, args: argparse.Namespace) -> int:
    """The command's answer, given only when it carries no workspace source's text (context_retrieval/withholding.py); the
    answer is held back until checked, so a refused one is never printed or written to a file."""
    source_paths = [document.path for document in store.documents_of_kind(index.conn, relations.SOURCE_KIND)]
    withheld = withholding.withheld_sources(index.root, source_paths, is_workspace_repository(index.root))
    if withheld and args.command == withholding.SQL_COMMAND:
        print(f"engine-context-retrieval: {withholding.refusal(args.command, '', withheld)}", file=sys.stderr)
        return EXIT_ERROR
    index = replace(index, withheld_sources=frozenset(source.path for source in withheld))
    answer = io.StringIO()
    with contextlib.redirect_stdout(answer), _answers_never_to_file():
        code = COMMANDS[args.command](index, args)
    refused = withholding.refusal(args.command, answer.getvalue(), withheld)
    if refused is not None:
        print(f"engine-context-retrieval: {refused}", file=sys.stderr)
        return EXIT_ERROR
    print(answer.getvalue(), end="")
    return code


if __name__ == "__main__":
    sys.exit(main())
