"""A ratified document's corrections: each commit that corrected its text after it was marked, named in the mark's
`corrected_in` (`guideline:members-and-grants` § Ratifying a Record, 4;
`decision:2027-01-01-a-correction-keeps-a-decisions-mark-and-the-mark-names-the-correcting-commit`).

A named commit keeps the mark only when it is in this history, changed the document, and names by trailer one Change that
covers the document as `corrected`; an altering Change clears the mark instead, so it is ratified again over its new text.
A Change's own record is corrected under that Change, since its record belongs to it and no other Change may cover it: the
commit names the record's own Change and was made before the record reached the default branch, since a flaw found after
a Change merged is fixed in a new Change
(`decision:2027-01-02-a-correction-keeps-a-changes-signature-and-the-signature-names-the-correcting-commit`); whether its
edit keeps the intention is the review's to judge.
Effect: reads commits with git and Change records from the working tree.
"""

import re
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import TYPE_CHECKING

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.document_kinds import RATIFIED_CORRECTIONS_FIELD
from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.versions.change_records import (
    CORRECTING_EFFECT,
    ChangeDeclaration,
    change_declaration,
    change_record_folder,
    document_uuid_of,
)
from convergence_engine_kernel.versions.history import is_ancestor
from convergence_engine_kernel.versions.index import default_branch_ref

if TYPE_CHECKING:
    from convergence_engine_kernel.lint.checks import DocumentSummary

CORRECTIONS_FIELD = RATIFIED_CORRECTIONS_FIELD
FULL_COMMIT = re.compile(r"^[0-9a-f]{40}$")
MERGED_CHANGE_CORRECTION = "was made after this Change merged: a flaw found once a Change has merged is fixed in a new Change"


def corrections_shape_problem(value: object) -> str | None:
    """What is wrong with a mark's `corrected_in`, as a phrase; None when it is a list of distinct full commits. Pure."""
    if not isinstance(value, list) or not value or not all(isinstance(entry, str) and FULL_COMMIT.match(entry) for entry in value):
        return f"{CORRECTIONS_FIELD} lists each correcting commit as its full 40-character hash"
    if len(set(value)) != len(value):
        return f"{CORRECTIONS_FIELD} names each commit once"
    return None


def correction_problem(
    document_uuid: str,
    document_path: str,
    change_uuids: tuple[str, ...],
    changed_paths: tuple[str, ...],
    change_of: Callable[[str], ChangeDeclaration | None],
) -> str | None:
    """Why a commit, given its trailers and the paths it changed, is not a correction of the document; None when it is. Pure."""
    if document_path not in changed_paths:
        return "did not change this document"
    if len(change_uuids) != 1:
        return "does not name exactly one Change by trailer"
    if change_uuids[0] == document_uuid:
        return None  # a Change's own record, corrected under that Change
    declaration = change_of(change_uuids[0])
    if declaration is None:
        return f"names Change {change_uuids[0]}, which no Change record here holds"
    effects = {covered.effect for covered in declaration.covered if covered.document_uuid == document_uuid}
    if effects != {CORRECTING_EFFECT}:
        return f"names Change {change_uuids[0]}, which does not cover this document as `{CORRECTING_EFFECT}` alone"
    return None


def change_reader(root: Path) -> Callable[[str], ChangeDeclaration | None]:
    """The Change record of a UUID, read from the folder its UUID's day names. Effect: reads files."""

    def read(change_uuid: str) -> ChangeDeclaration | None:
        try:
            folder = root / change_record_folder(change_uuid)
        except ValueError:
            return None
        for path in sorted(folder.glob("*.md")) if folder.is_dir() else ():
            declaration = change_declaration(path.read_text(encoding="utf-8"))
            if declaration is not None and declaration.change_uuid == change_uuid:
                return declaration
        return None

    return read


def commit_correction_problem(root: Path, document_uuid: str, document_path: str, commit: str) -> str | None:
    """Why `commit` is not a correction of the document in this history; None when it is. Effect: reads git."""
    if not is_ancestor(root, commit, "HEAD"):
        return "is not a commit in this history"
    try:
        facts = git.commits_of(root, "-1", commit)
    except KernelError:
        return "cannot be read"
    if not facts:
        return "cannot be read"
    held_path = path_held_at(root, commit, document_uuid, document_path, facts[0].paths)
    problem = correction_problem(document_uuid, held_path, facts[0].change_uuids, facts[0].paths, change_reader(root))
    if problem is None and facts[0].change_uuids == (document_uuid,) and made_after_merge(root, held_path, commit):
        return MERGED_CHANGE_CORRECTION
    return problem


def made_after_merge(root: Path, record_path: str, commit: str) -> bool:
    """Whether `commit` came after the Change record at `record_path` reached the default branch. Effect: reads git."""
    sealed_at = git.sealing_commit(root, record_path, default_branch_ref(root, None))
    return sealed_at is not None and is_ancestor(root, sealed_at, commit)


def path_held_at(root: Path, commit: str, document_uuid: str, document_path: str, changed_paths: tuple[str, ...]) -> str:
    """The path the document held when `commit` changed it: its path now, or, for a document reslugged since, the changed
    file that holds its UUID at that commit. Effect: reads git."""
    if document_path in changed_paths:
        return document_path
    candidates = [path for path in changed_paths if path.endswith(".md")]
    texts = git.read_objects(root, [f"{commit}:{path}" for path in candidates])
    for path in candidates:
        text = texts.get(f"{commit}:{path}")
        if text is not None and document_uuid_of(text) == document_uuid:
            return path
    return document_path


def check_mark_corrections(root: Path, summaries: Iterable[DocumentSummary]) -> list[Finding]:
    """`MARK_CORRECTION`: every commit a mark's `corrected_in` names is a correction of its document under a correcting Change."""
    findings = []
    for summary in summaries:
        commits = (summary.mark or {}).get(CORRECTIONS_FIELD)
        if not isinstance(commits, list):
            continue
        for commit in commits:
            problem = commit_correction_problem(root, summary.document_uuid, summary.path, commit)
            if problem is not None:
                findings.append(
                    Finding("MARK_CORRECTION", summary.path, f"ratified: {CORRECTIONS_FIELD} names {commit[:12]}, which {problem}")
                )
    return findings
