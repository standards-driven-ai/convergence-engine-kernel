"""What changed in each living record a record cites, since the version it cites (`guideline:finding-context`).

A living record is edited in place, so a citation of it names a version. For each one this gives the text at the cited
version, the current text, a unified diff between them and the Changes that reached the default branch in between,
each marked altering or correcting. The cited version is read through `queries.cited_commit` alone, so the citation's
version form can change without touching anything here. A sealed record's text never changes, so it gets no view.

Git work is bulk and bounded: the version index lists the Changes, and one `git cat-file --batch` reads every cited
text and Change record (a second only for a record renamed since it was cited).
"""

import datetime
import difflib
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from convergence_engine_kernel.context_retrieval import git_state, store
from convergence_engine_kernel.context_retrieval.relations import Reader
from convergence_engine_kernel.versions import history, queries
from convergence_engine_kernel.versions import store as versions_store
from convergence_engine_kernel.versions.change_records import ALTERING_EFFECT, front_matter_fields
from convergence_engine_kernel.versions.citations import Citation, citations_of
from convergence_engine_kernel.versions.index import VersionIndex

CORRECTING_EFFECT = "corrected"
EFFECT_MARKS = {ALTERING_EFFECT: "altering", CORRECTING_EFFECT: "correcting"}

VERSIONED = "versioned"
NO_VERSION_CITED = "no version cited"
PENDING = "pending"
NOT_RESOLVABLE = "not resolvable"
NOT_LIVING = "not living"
HELD_ELSEWHERE = "held elsewhere"
NO_HISTORY = "no history here"


@dataclass(frozen=True)
class ChangeBetween:
    change_uuid: str
    effect: str
    commit: str  # the first-parent commit where it reached the default branch
    committed_on: datetime.date
    record_path: str  # the Change record's path in that commit
    title: str | None = None  # read from the Change record as it reached the line; None when git could not give it

    @property
    def mark(self) -> str:
        return effect_mark(self.effect)

    @property
    def record_object(self) -> str:
        return f"{self.commit}:{self.record_path}"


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


@dataclass(frozen=True)
class SinceCited:
    views: list[CitedView]
    branch: str | None  # the default branch the Changes were read from; None when no view needed history
    tip: str | None


def effect_mark(effect: str) -> str:
    """How a Change's effect on a record reads: altering or correcting; any other effect by its own name."""
    return EFFECT_MARKS.get(effect, effect)


def unified_diff(cited: str, current: str, cited_label: str, current_label: str) -> str:
    """A unified diff from the cited text to the current one; empty when they are the same."""
    lines = difflib.unified_diff(cited.splitlines(keepends=True), current.splitlines(keepends=True), cited_label, current_label)
    return "".join(line if line.endswith("\n") else line + "\n" for line in lines)


def citations_in(fields: dict[str, Any], wanted: Iterable[str]) -> list[Citation]:
    """The reference objects in a record's front matter, in the fields named, or in every field when none is."""
    named = frozenset(wanted)
    return [citation for citation in citations_of(fields) if not named or citation.field in named]


def path_at(current_path: str, renames: list[tuple[str, str]]) -> str:
    """The path a file had before the renames listed (oldest first), followed back from its current path."""
    path = current_path
    for old, new in reversed(renames):
        if new == path:
            path = old
    return path


def _first_view(reader: Reader, root: Path, citation: Citation, version_index: Callable[[], VersionIndex]) -> CitedView:
    """Where a citation stands before any text is read: its read point resolved, or why it has none."""
    if citation.workspace_uuid:
        return CitedView(citation, None, HELD_ELSEWHERE, f"held by workspace {citation.workspace_uuid}, which answers for it")
    found = store.documents_where(reader.conn, "d.record_uuid = ?", (citation.record_uuid,))
    if not found:
        return CitedView(citation, None, HELD_ELSEWHERE, "no record here holds this UUID; the repository that holds it answers for it")
    target = found[0]
    kind = reader.catalog.by_cited_as(target.kind) if target.kind else None
    if kind is None or not kind.living:
        return CitedView(citation, target, NOT_LIVING, "its text is never edited in place, so every citation of it reads the same text")
    current = (root / target.path).read_text(encoding="utf-8")
    index = version_index()
    match queries.cited_commit(index, root, citation):
        case queries.NoVersionCited():
            return CitedView(citation, target, NO_VERSION_CITED, "the citation and its result name no version", current_text=current)
        case queries.VersionPending(detail=detail):
            return CitedView(citation, target, PENDING, detail, current_text=current)
        case queries.VersionNotResolvable(detail=detail):
            return CitedView(citation, target, NOT_RESOLVABLE, detail, current_text=current)
        case queries.CitedCommit(commit=commit, seq=seq):
            if not versions_store.record_is_known(index.conn, citation.record_uuid):
                return CitedView(citation, target, NO_HISTORY, f"{index.branch_ref} holds no history of it", current_text=current)
            rows = queries.changes_since(index, citation.record_uuid, seq)
            changes = tuple(
                ChangeBetween(
                    row.change_uuid,
                    row.effect,
                    row.commit_id,
                    datetime.datetime.fromtimestamp(row.committed_at, tz=datetime.UTC).date(),
                    row.path,
                )
                for row in rows
            )
            return CitedView(citation, target, VERSIONED, "", cited_commit=commit, current_text=current, changes=changes)


def _title(text: str | None) -> str | None:
    fields = front_matter_fields(text) if text is not None else None
    title = fields.get("title") if fields else None
    return title if isinstance(title, str) else None


def _cited_object(view: CitedView) -> str:
    return f"{view.cited_commit}:{view.target.path if view.target else ''}"


def _completed(view: CitedView, texts: dict[str, str]) -> CitedView:
    if view.status != VERSIONED or view.target is None or view.cited_commit is None:
        return view
    cited = texts.get(_cited_object(view))
    changes = tuple(replace(change, title=_title(texts.get(change.record_object))) for change in view.changes)
    if cited is None:
        detail = f"its file is not in {view.cited_commit} at {view.target.path} or a path it was renamed from"
        return replace(view, status=NOT_RESOLVABLE, detail=detail, changes=changes)
    current = view.current_text or ""
    diff = unified_diff(cited, current, f"{view.target.path} at {view.cited_commit}", f"{view.target.path} now")
    return replace(view, cited_text=cited, diff=diff, changes=changes)


def _renamed_texts(root: Path, views: list[CitedView], texts: dict[str, str]) -> dict[str, str]:
    """The cited text of each record whose file had another path at the cited commit, keyed as if it had not moved."""
    specs = {}
    for view in views:
        if view.status != VERSIONED or view.target is None or view.cited_commit is None:
            continue
        if _cited_object(view) not in texts:
            earlier = path_at(view.target.path, git_state.renamed_paths(root, view.cited_commit))
            specs[_cited_object(view)] = f"{view.cited_commit}:{earlier}"
    read = history.read_blobs(root, specs.values()) if specs else {}
    return {current: read[earlier] for current, earlier in specs.items() if earlier in read}


def since_cited(
    reader: Reader, root: Path, document: store.Document, fields: Iterable[str], open_index: Callable[[], VersionIndex]
) -> SinceCited:
    """Each citation in the record's front matter, with the versioned view of every living record it cites.

    `open_index` gives the version index, brought up to date; it is called only when a living record is cited, so a
    record citing only sealed ones never needs history. It raises `HistoryUnavailable` where history is missing.
    """
    opened: list[VersionIndex] = []

    def version_index() -> VersionIndex:
        if not opened:
            opened.append(open_index())
        return opened[0]

    front_matter = front_matter_fields((root / document.path).read_text(encoding="utf-8")) or {}
    views = [_first_view(reader, root, citation, version_index) for citation in citations_in(front_matter, fields)]
    specs = {_cited_object(view) for view in views if view.status == VERSIONED}
    specs |= {change.record_object for view in views for change in view.changes}
    texts = history.read_blobs(root, specs) if specs else {}
    texts |= _renamed_texts(root, views, texts)
    completed = [_completed(view, texts) for view in views]
    index = opened[0] if opened else None
    return SinceCited(completed, index.branch_ref if index else None, index.tip if index else None)
