"""What changed in each living document a document cites, since the version it cites (`guideline:finding-context`).

A living document is edited in place, so a citation of it names a version. For each one this gives the text at the cited
version, the current text, a unified diff between them and the Changes that reached the default branch in between,
each marked altering or correcting. The cited version is read through `queries.cited_commits` alone, so the citation's
version form can change without touching anything here. A sealed record's text never changes, so it gets no view.

Git work is bulk and bounded: the version index lists the Changes, and one `git cat-file --batch` reads every cited
text and Change record (a second only for a document renamed since it was cited).

A document of the pinned kernel, cited from an engine, is read in the kernel's own history: a local clone of the kernel
that holds the pinned commit (`KernelHistory`). Its Changes are those up to the pinned commit, and its current text is
the pinned one, the copy the installed kernel carries. Without such a clone it is held elsewhere, and the view says how
to give one.

A backlog item takes no version (guideline:versioning § A Document's Number), so a citation of it is listed as unversioned,
with its current text when cited in a field.

A living document cited by a plain ID (`kind:slug` or its UUID), in the body or in a front-matter field, names no version,
so it is listed once as "no version cited", without its text: the reader can follow it with `show`, or cite it with a
version.
"""

import datetime
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from convergence_engine_kernel.context_retrieval import git_state, store
from convergence_engine_kernel.context_retrieval.extraction import CITES, CITES_BY_UUID, FRONT_MATTER_SECTION
from convergence_engine_kernel.context_retrieval.relations import Reader
from convergence_engine_kernel.versions import history, queries
from convergence_engine_kernel.versions import store as versions_store
from convergence_engine_kernel.versions.change_records import ALTERING_EFFECT, MIGRATING_EFFECT, front_matter_fields
from convergence_engine_kernel.versions.citations import Citation, citations_of
from convergence_engine_kernel.versions.index import VersionIndex
from convergence_engine_kernel.versions.text_diffs import changed_lines, unified_diff, without_hunks_made_by

CORRECTING_EFFECT = "corrected"
EFFECT_MARKS = {ALTERING_EFFECT: "altering", CORRECTING_EFFECT: "correcting"}

VERSIONED = "versioned"
NO_VERSION_CITED = "no version cited"
PENDING = "pending"
NOT_RESOLVABLE = "not resolvable"
NOT_LIVING = "not living"
HELD_ELSEWHERE = "held elsewhere"
NO_HISTORY = "no history here"
UNVERSIONED = "unversioned"
BACKLOG_ITEM_KIND = "backlog"  # how a backlog item's kind is cited
BACKLOG_ITEM_DETAIL = "a backlog item takes no version, so its current text is the one to read"
PROSE_FIELD = "body"  # the field a view names for a living document cited in the body as a plain ID


@dataclass(frozen=True)
class ChangeBetween:
    change_uuid: str
    effect: str
    commit: str  # the first-parent commit where it reached the default branch
    committed_on: datetime.date
    document_path: str  # the Change record's path in that commit
    title: str | None = None  # read from the Change record as it reached the line; None when git could not give it

    @property
    def mark(self) -> str:
        return effect_mark(self.effect)

    @property
    def document_object(self) -> str:
        return f"{self.commit}:{self.document_path}"


@dataclass(frozen=True)
class KernelHistory:
    """Where the pinned kernel's documents are read from: their path prefix in this repository's index, and a local clone
    of the kernel indexed up to the pinned commit."""

    path_prefix: str  # the installed kernel's data directory, relative to the repository root
    clone: Path
    open_index: Callable[[], VersionIndex]  # the clone's version index, its line ending at the pinned commit


class _Once:
    """A version index opened on first use, and only then."""

    def __init__(self, open_index: Callable[[], VersionIndex]) -> None:
        self._open_index = open_index
        self.opened: VersionIndex | None = None

    def __call__(self) -> VersionIndex:
        if self.opened is None:
            self.opened = self._open_index()
        return self.opened


@dataclass(frozen=True)
class _Source:
    root: Path  # the repository whose history holds the document
    open_index: _Once
    path_prefix: str = ""  # stripped from a document's path in this repository's index to give its path in that history

    def history_path(self, path: str) -> str:
        return path.removeprefix(self.path_prefix + "/") if self.path_prefix else path


@dataclass(frozen=True)
class CitedView:
    citation: Citation
    target: store.Document | None
    status: str
    detail: str
    cited_commit: str | None = None
    cited_text: str | None = None
    current_text: str | None = None
    diff: str = ""
    changes: tuple[ChangeBetween, ...] = ()
    source: _Source | None = None  # the history the cited text and the Changes are read from
    migrations_left_out: int = 0  # migrations between, left out of `changes` since they carry no meaning
    hunks_left_out: int = 0  # diff hunks only those migrations made, left out of `diff`


@dataclass(frozen=True)
class SinceCited:
    views: list[CitedView]
    branch: str | None  # the default branch the Changes were read from; None when no view needed history
    tip: str | None
    kernel_tip: str | None = None  # the pinned kernel commit its documents' Changes were read up to; None when none was read


def effect_mark(effect: str) -> str:
    """How a Change's effect on a document reads: altering or correcting; any other effect by its own name."""
    return EFFECT_MARKS.get(effect, effect)


def citations_in(fields: dict[str, Any], wanted: Iterable[str]) -> list[Citation]:
    """The reference objects in a document's front matter, in the fields named, or in every field when none is."""
    named = frozenset(wanted)
    return [citation for citation in citations_of(fields) if not named or citation.field in named]


def path_at(current_path: str, renames: list[tuple[str, str]]) -> str:
    """The path a file had before the renames listed (oldest first), followed back from its current path."""
    path = current_path
    for old, new in reversed(renames):
        if new == path:
            path = old
    return path


@dataclass(frozen=True)
class _NeedsHistory:
    """A citation of a living document whose version is read from a history, with what was found before reading it."""

    citation: Citation
    target: store.Document
    current_text: str
    source: _Source


def _view_before_history(
    reader: Reader, root: Path, citation: Citation, sources: Callable[[str], _Source | str], held: Mapping[str, list[store.Document]]
) -> CitedView | _NeedsHistory:
    """Where a citation stands before any history is read: its view when none is needed, else what reading it needs.
    `held` maps each cited UUID to the documents here that hold it, read for every citation at once."""
    if citation.workspace_uuid:
        return CitedView(citation, None, HELD_ELSEWHERE, f"held by workspace {citation.workspace_uuid}, which answers for it")
    found = held.get(citation.document_uuid, [])
    if not found:
        return CitedView(citation, None, HELD_ELSEWHERE, "no document here holds this UUID; the repository that holds it answers for it")
    target = found[0]
    if not _is_living(reader, target):
        return CitedView(citation, target, NOT_LIVING, "its text is never edited in place, so every citation of it reads the same text")
    current = (root / target.path).read_text(encoding="utf-8")
    if target.kind == BACKLOG_ITEM_KIND:
        return CitedView(citation, target, UNVERSIONED, BACKLOG_ITEM_DETAIL, current_text=current)
    source = sources(target.path)
    if isinstance(source, str):
        return CitedView(citation, target, HELD_ELSEWHERE, source, current_text=current)
    return _NeedsHistory(citation, target, current, source)


def _views_from_history(source: _Source, needs: list[_NeedsHistory]) -> list[CitedView]:
    """Each citation's view from its source's version index: its version resolved, or why it has none. Every document is
    read in a fixed number of queries, however many are cited (`queries.record_histories`, `queries.cited_commits`)."""
    index = source.open_index()
    uuids = {need.citation.document_uuid for need in needs}
    histories = queries.document_histories(index, uuids)
    known = versions_store.known_documents(index.conn, uuids)
    points = queries.cited_commits(index, [need.citation for need in needs], histories)
    views = []
    for need, point in zip(needs, points, strict=True):
        citation, target, current = need.citation, need.target, need.current_text
        match point:
            case queries.NoVersionCited():
                view = CitedView(citation, target, NO_VERSION_CITED, "the citation and its result name no version", current_text=current)
            case queries.VersionPending(detail=detail):
                view = CitedView(citation, target, PENDING, detail, current_text=current)
            case queries.VersionNotResolvable(detail=detail):
                view = CitedView(citation, target, NOT_RESOLVABLE, detail, current_text=current)
            case queries.CitedCommit(commit=commit, seq=seq):
                if citation.document_uuid not in known:
                    view = CitedView(citation, target, NO_HISTORY, f"{index.branch_ref} holds no history of it", current_text=current)
                else:
                    changes = tuple(
                        ChangeBetween(
                            row.change_uuid,
                            row.effect,
                            row.commit_id,
                            datetime.datetime.fromtimestamp(row.committed_at, tz=datetime.UTC).date(),
                            row.path,
                        )
                        for row in histories[citation.document_uuid].changes_after(seq)
                    )
                    view = CitedView(citation, target, VERSIONED, "", commit, current_text=current, changes=changes, source=need.source)
        views.append(view)
    return views


def _is_living(reader: Reader, target: store.Document) -> bool:
    kind = reader.catalog.by_cited_as(target.kind) if target.kind else None
    return kind is not None and kind.living


def plain_id_views(
    reader: Reader,
    document: store.Document,
    cited_by_reference: frozenset[str],
    fields: tuple[str, ...],
    outbound: list[store.Edge] | None = None,
    targets: Mapping[int, store.Document] | None = None,
) -> list[CitedView]:
    """Each living document cited by a plain ID (`kind:slug` or a UUID), in the body or in a front-matter field, that no
    reference object cites: once, as naming no version. With `fields`, only those front-matter fields are read.
    `outbound` and `targets` are the document's links and what they name, when already read for many documents."""

    def wanted(edge: store.Edge) -> bool:
        if edge.section == FRONT_MATTER_SECTION:
            return not fields or edge.relation in fields
        return not fields and edge.relation in (CITES, CITES_BY_UUID)

    links = store.outbound(reader.conn, document.file_id) if outbound is None else outbound
    edges = [edge for edge in links if edge.target is not None and wanted(edge)]
    if targets is None:
        targets = store.documents_by_ids(reader.conn, {edge.target for edge in edges if edge.target is not None})
    views: dict[str, CitedView] = {}
    for edge in edges:
        target = targets.get(edge.target) if edge.target is not None else None
        if target is None or target.document_uuid is None or target.file_id == document.file_id:
            continue
        if target.document_uuid in cited_by_reference or target.document_uuid in views or not _is_living(reader, target):
            continue
        in_front_matter = edge.section == FRONT_MATTER_SECTION
        citation = Citation(edge.relation if in_front_matter else PROSE_FIELD, target.document_uuid, target.title, None)
        where = f"in {edge.relation}" if in_front_matter else f"in the body (§ {edge.section})"
        if target.kind == BACKLOG_ITEM_KIND:
            views[target.document_uuid] = CitedView(citation, target, UNVERSIONED, f"cited {where}; {BACKLOG_ITEM_DETAIL}")
            continue
        detail = f"cited {where} as `{edge.raw}`, a plain ID, which names no version"
        views[target.document_uuid] = CitedView(citation, target, NO_VERSION_CITED, detail)
    return list(views.values())


def _title(text: str | None) -> str | None:
    fields = front_matter_fields(text) if text is not None else None
    title = fields.get("title") if fields else None
    return title if isinstance(title, str) else None


def _cited_object(view: CitedView) -> str:
    path = view.target.path if view.target else ""
    return f"{view.cited_commit}:{view.source.history_path(path) if view.source else path}"


def _completed(view: CitedView, texts: dict[str, str]) -> CitedView:
    if view.status != VERSIONED or view.target is None or view.cited_commit is None:
        return view
    cited = texts.get(_cited_object(view))
    changes = tuple(replace(change, title=_title(texts.get(change.document_object))) for change in view.changes)
    if cited is None:
        detail = f"its file is not in {view.cited_commit} at {view.target.path} or a path it was renamed from"
        return replace(view, status=NOT_RESOLVABLE, detail=detail, changes=changes)
    current = view.current_text or ""
    diff = unified_diff(cited, current, f"{view.target.path} at {view.cited_commit}", f"{view.target.path} now")
    return replace(view, cited_text=cited, diff=diff, changes=changes)


def _renamed_texts(root: Path, views: list[CitedView], texts: dict[str, str]) -> dict[str, str]:
    """The cited text of each document whose file had another path at the cited commit, keyed as if it had not moved."""
    specs = {}
    for view in views:
        if view.status != VERSIONED or view.target is None or view.cited_commit is None:
            continue
        if _cited_object(view) not in texts and _cited_object(view) not in specs:
            history_path = view.source.history_path(view.target.path) if view.source else view.target.path
            earlier = path_at(history_path, git_state.renamed_paths(root, view.cited_commit))
            specs[_cited_object(view)] = f"{view.cited_commit}:{earlier}"
    read = history.read_blobs(root, specs.values()) if specs else {}
    return {current: read[earlier] for current, earlier in specs.items() if earlier in read}


@dataclass(frozen=True)
class SinceCitedMany:
    """The since-cited view of every subject's citations: each subject's views, in its citations' order. Views of the same
    document at the same version share one reading, so a document cited by many subjects is read once."""

    by_subject: dict[int, list[CitedView]]
    branch: str | None
    tip: str | None
    kernel_tip: str | None = None

    def of(self, document: store.Document) -> SinceCited:
        return SinceCited(self.by_subject.get(document.file_id, []), self.branch, self.tip, self.kernel_tip)


def view_key(view: CitedView) -> tuple[str, str | None, str | None, str]:
    """What makes two views one reading: the document, the version cited, where it is held, and the status found."""
    return (view.citation.document_uuid, view.citation.version, view.citation.workspace_uuid, view.status)


def since_cited_many(
    reader: Reader,
    root: Path,
    documents: Iterable[store.Document],
    fields: Iterable[str],
    open_index: Callable[[], VersionIndex],
    kernel: KernelHistory | None = None,
    kernel_prefix: str | None = None,
    migrations: bool = False,
) -> SinceCitedMany:
    """Each citation in each document's front matter, with the versioned view of every living document it cites. A migration
    between carries no meaning for a reader, so it is left out of the Changes and the hunks only migrations made are left
    out of the diff, both counted, unless `migrations`.

    `open_index` gives the version index, brought up to date; it is called only when a living document is cited, so
    documents citing only sealed ones never need history. It raises `HistoryUnavailable` where history is missing. A document
    whose path starts with `kernel_prefix` (or `kernel.path_prefix`) is the pinned kernel's, read in `kernel`'s clone
    when one is given. The index is read in three queries for every subject at once; each distinct cited document and
    version is resolved once, every document's versions in a fixed number of queries per history, and every cited text
    is read in one `git cat-file --batch` per history.
    """
    own = _Source(root, _Once(open_index))
    pinned = _Source(kernel.clone, _Once(kernel.open_index), kernel.path_prefix) if kernel else None
    prefix = kernel.path_prefix if kernel else kernel_prefix

    def source_of(path: str) -> _Source | str:
        if prefix is None or not path.startswith(prefix + "/"):
            return own
        return pinned or (
            "the pinned kernel holds it, and no clone of the kernel holding the pinned commit was given; "
            "give one with --kernel-clone to read its history"
        )

    subjects = list({document.file_id: document for document in documents}.values())
    named = tuple(fields)
    citations = {d.file_id: citations_in(front_matter_fields((root / d.path).read_text(encoding="utf-8")) or {}, named) for d in subjects}
    held = store.documents_by_uuids(reader.conn, {c.document_uuid for found in citations.values() for c in found})
    outbound: dict[int, list[store.Edge]] = {}
    for edge in store.outbound_many(reader.conn, [d.file_id for d in subjects]):
        outbound.setdefault(edge.source, []).append(edge)
    targets = store.documents_by_ids(reader.conn, {e.target for edges in outbound.values() for e in edges if e.target is not None})
    before: dict[tuple[str, str | None, str | None], CitedView | _NeedsHistory] = {}
    for found in citations.values():
        for citation in found:
            key = (citation.document_uuid, citation.version, citation.workspace_uuid)
            if key not in before:
                before[key] = _view_before_history(reader, root, citation, source_of, held)
    first = {key: view for key, view in before.items() if isinstance(view, CitedView)}
    for source in (own, pinned):
        waiting = [(key, need) for key, need in before.items() if isinstance(need, _NeedsHistory) and need.source is source]
        if source is not None and waiting:
            first |= dict(zip((key for key, _ in waiting), _views_from_history(source, [need for _, need in waiting]), strict=True))
    by_subject: dict[int, list[CitedView]] = {}
    for document in subjects:
        views = []
        for citation in citations[document.file_id]:
            key = (citation.document_uuid, citation.version, citation.workspace_uuid)
            views.append(replace(first[key], citation=citation))
        cited = frozenset(citation.document_uuid for citation in citations[document.file_id])
        views += plain_id_views(reader, document, cited, named, outbound.get(document.file_id, []), targets)
        by_subject[document.file_id] = views
    every = [view for views in by_subject.values() for view in views]
    texts: dict[_Source, dict[str, str]] = {}
    for source in (own, pinned):
        if source is None:
            continue
        mine = [view for view in every if view.source is source]
        specs = {_cited_object(view) for view in mine if view.status == VERSIONED}
        specs |= {change.document_object for view in mine for change in view.changes}
        read = history.read_blobs(source.root, specs) if specs else {}
        texts[source] = read | _renamed_texts(source.root, mine, read)
    completed = {
        file_id: [_completed(view, texts.get(view.source, {}) if view.source else {}) for view in views]
        for file_id, views in by_subject.items()
    }
    if not migrations:
        for source in (own, pinned):
            if source is not None:
                completed = _without_migrations(source, completed)
    index = own.open_index.opened
    kernel_index = pinned.open_index.opened if pinned else None
    return SinceCitedMany(
        completed, index.branch_ref if index else None, index.tip if index else None, kernel_index.tip if kernel_index else None
    )


def _without_migrations(source: _Source, by_subject: dict[int, list[CitedView]]) -> dict[int, list[CitedView]]:
    """Each view read from `source` without the migrations between and the diff hunks only they made, both counted. The
    migrations' own edits are read from the version index's touches, in one query and one `git cat-file --batch`."""
    mine = [view for views in by_subject.values() for view in views if view.source is source and view.status == VERSIONED]
    migrating = {(view.citation.document_uuid, c.change_uuid) for view in mine for c in view.changes if c.effect == MIGRATING_EFFECT}
    if not migrating:
        return by_subject
    touches = [
        touch
        for touch in versions_store.document_touches_many(source.open_index().conn, {record for record, _ in migrating})
        if (touch.document_uuid, touch.change_uuid) in migrating
    ]
    specs = [(f"{touch.commit_id}^:{touch.path}", f"{touch.commit_id}:{touch.path}") for touch in touches]
    texts = history.read_blobs(source.root, {spec for pair in specs for spec in pair})
    edits: dict[str, tuple[set[str], set[str]]] = {}
    for touch, (before, after) in zip(touches, specs, strict=True):
        removed, added = changed_lines(texts.get(before), texts.get(after))
        found = edits.setdefault(touch.document_uuid, (set(), set()))
        found[0].update(removed)
        found[1].update(added)

    def lean(view: CitedView) -> CitedView:
        if view.source is not source or view.status != VERSIONED:
            return view
        kept = tuple(change for change in view.changes if change.effect != MIGRATING_EFFECT)
        if len(kept) == len(view.changes):
            return view
        removed, added = edits.get(view.citation.document_uuid, (set(), set()))
        diff, dropped = without_hunks_made_by(view.diff, frozenset(removed), frozenset(added))
        return replace(view, changes=kept, diff=diff, migrations_left_out=len(view.changes) - len(kept), hunks_left_out=dropped)

    return {file_id: [lean(view) for view in views] for file_id, views in by_subject.items()}


def since_cited(
    reader: Reader,
    root: Path,
    document: store.Document,
    fields: Iterable[str],
    open_index: Callable[[], VersionIndex],
    kernel: KernelHistory | None = None,
    kernel_prefix: str | None = None,
) -> SinceCited:
    """Each citation in the document's front matter, with the versioned view of every living document it cites."""
    return since_cited_many(reader, root, [document], fields, open_index, kernel, kernel_prefix).of(document)
