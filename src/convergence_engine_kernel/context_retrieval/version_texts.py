"""A document at several versions, in one answer: one text whole, the rest as diffs from it (`read <document>@<version>…`).

Asking for a document at several versions usually means asking what changed between them, and each whole text repeats
most of the others. So one text is given whole, the base, and every other version as a unified diff from the base:

- the base is the version `--against` names; else the current text, when the document is also asked for without a version
  (the latest); else the newest version asked for;
- `--whole-versions` gives each version's whole text instead.

A version is read where the version index says it began (`versions.queries.cited_commits`, the one place a version's form
is read), so every version of every document asked about is resolved in a fixed number of queries, and every text is read in
one `git cat-file --batch`.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.context_retrieval import git_state, store
from convergence_engine_kernel.context_retrieval.since_cited import path_at
from convergence_engine_kernel.versions import history, queries
from convergence_engine_kernel.versions.citations import Citation
from convergence_engine_kernel.versions.index import VersionIndex
from convergence_engine_kernel.versions.text_diffs import unified_diff
from convergence_engine_kernel.versions.version_form import parsed_version

VERSION_SEPARATOR = "@"
CURRENT = "current"  # the document's text in this checkout: its latest
READ_FIELD = "read"  # the field a version asked for by `read` is cited from, for the version reader


def split_versioned(subject: str) -> tuple[str, str] | None:
    """(document, version) for a subject that names a version (`guideline:x@v2`); None for one that names none."""
    record, separator, version = subject.rpartition(VERSION_SEPARATOR)
    if not separator or not record or parsed_version(version) is None:
        return None
    return record, version


@dataclass(frozen=True)
class VersionsAsked:
    """One document and the versions of it a call asked for, in the order asked; `current` when also asked without one."""

    document: store.Document
    versions: tuple[str, ...]
    current: bool


@dataclass(frozen=True)
class VersionText:
    """One version of a document as the answer gives it: whole, or as a diff from the base; or why it has no text."""

    document: store.Document
    version: str  # a version as asked, or `current`
    text: str | None  # the whole text, or the diff from `diff_from`; None when the version names no text here
    diff_from: str | None = None
    problem: str | None = None

    @property
    def key(self) -> str:
        """How the answer names it: the document's ID, with the version unless it is the current text."""
        name = self.document.document_id or self.document.path
        return name if self.version == CURRENT else f"{name}{VERSION_SEPARATOR}{self.version}"

    @property
    def identity(self) -> str:
        """What a session holds it by: the document's UUID, the version, and the base a diff is taken from."""
        name = self.document.document_uuid or self.document.path
        held = name if self.version == CURRENT else f"{name}{VERSION_SEPARATOR}{self.version}"
        return held + (f" from {self.diff_from}" if self.diff_from else "")


def _point_seq(point: queries.ReadPoint) -> int | None:
    return point.seq if isinstance(point, queries.CitedCommit) else None


def _problem(point: queries.ReadPoint) -> str:
    match point:
        case queries.VersionPending(detail=detail) | queries.VersionNotResolvable(detail=detail):
            return detail
        case _:
            return "it names no version"


def version_texts(
    root: Path, asked: Iterable[VersionsAsked], open_index: Callable[[], VersionIndex], against: str | None, whole: bool
) -> list[VersionText]:
    """Each version asked for of each document: the base whole, the rest as diffs from it (each whole with `whole`)."""
    requests = list(asked)
    wanted = [(request, version) for request in requests for version in dict.fromkeys([*request.versions, *([against] if against else [])])]
    if not wanted:
        return []
    index = open_index()
    citations = [
        Citation(READ_FIELD, str(request.document.document_uuid), request.document.title, None, version) for request, version in wanted
    ]
    points = queries.cited_commits(index, citations)
    resolved = dict(zip(((r.document.file_id, v) for r, v in wanted), points, strict=True))
    texts = _texts_at(root, {key: point for key, point in resolved.items() if isinstance(point, queries.CitedCommit)}, requests)
    answer: list[VersionText] = []
    for request in requests:
        document = request.document
        by_version: dict[str, str | None] = {version: texts.get((document.file_id, version)) for version in request.versions}
        if against:
            by_version.setdefault(against, texts.get((document.file_id, against)))
        if request.current:
            by_version[CURRENT] = (root / document.path).read_text(encoding="utf-8")
        base = _base(request, against, resolved)
        base_text = by_version.get(base) if base else None
        for version in [*([base] if base else []), *[v for v in by_version if v != base]]:
            text = by_version[version]
            if text is None:
                point = resolved.get((document.file_id, version))
                problem = _problem(point) if point is not None else "its text is not in history"
                if isinstance(point, queries.CitedCommit):
                    problem = f"its file is not in {point.commit} at {document.path} or a path it was renamed from"
                answer.append(VersionText(document, version, None, problem=problem))
            elif whole or base is None or base_text is None or version == base:
                answer.append(VersionText(document, version, text))
            else:
                diff = unified_diff(base_text, text, f"{_named(document, base)}", f"{_named(document, version)}")
                answer.append(VersionText(document, version, diff or f"unchanged from {base}\n", diff_from=base))
    return answer


def _named(document: store.Document, version: str) -> str:
    name = document.document_id or document.path
    return name if version == CURRENT else f"{name}{VERSION_SEPARATOR}{version}"


def _base(request: VersionsAsked, against: str | None, resolved: dict[tuple[int, str], queries.ReadPoint]) -> str | None:
    """The version every other is diffed from: the one named, else the current text when asked, else the newest asked."""
    if against:
        return against
    if request.current:
        return CURRENT
    seqs = {version: _point_seq(resolved[(request.document.file_id, version)]) for version in request.versions}
    placed = [(seq, version) for version, seq in seqs.items() if seq is not None]
    return max(placed)[1] if placed else None


def _texts_at(root: Path, points: dict[tuple[int, str], queries.CitedCommit], requests: list[VersionsAsked]) -> dict[tuple[int, str], str]:
    """The text of each document at each commit, in one `git cat-file --batch` (a second only for a file renamed since)."""
    documents = {request.document.file_id: request.document for request in requests}
    specs = {key: f"{point.commit}:{documents[key[0]].path}" for key, point in points.items()}
    read = history.read_blobs(root, specs.values()) if specs else {}
    missing = {key: point for key, point in points.items() if specs[key] not in read}
    earlier = {
        key: f"{point.commit}:{path_at(documents[key[0]].path, git_state.renamed_paths(root, point.commit))}"
        for key, point in missing.items()
    }
    read |= history.read_blobs(root, earlier.values()) if earlier else {}
    return {key: read[spec] for key, spec in specs.items() if spec in read} | {
        key: read[spec] for key, spec in earlier.items() if spec in read
    }
