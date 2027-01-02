"""The sections of each Markdown file each commit altered, for the index: read from git, mapped to headings by
`section_alterations`, and shown where a Change or a standard is shown (guideline:finding-context § What the Tool Reads).

Nothing is written into a Change: its commits name it by trailer, and the sections follow from their patches.
"""

import sqlite3
from collections.abc import Iterable
from pathlib import Path

from convergence_engine_kernel.context_retrieval import git_state, store
from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.section_alterations import (
    RETITLED,
    FilePatch,
    SectionAlteration,
    parse_patch,
    section_label,
    sections_altered,
)
from convergence_engine_kernel.versions.change_records import is_change_record_path
from convergence_engine_kernel.versions.history import read_blobs

HEADER_EFFECT = "header"


def _rows(commit: str, patch: FilePatch, texts: dict[str, str]) -> list[store.SectionRow]:
    old = texts.get(patch.old_blob) if patch.old_blob else None
    new = texts.get(patch.new_blob) if patch.new_blob else None
    if (patch.old_blob and old is None) or (patch.new_blob and new is None):
        return []  # a blob this clone does not hold: the commit's paths still say the file changed
    altered = sections_altered(old, new, patch.hunks)
    if altered.whole is not None:
        return [store.SectionRow(commit, patch.path, None, altered.whole)]
    rows = [store.SectionRow(commit, patch.path, None, HEADER_EFFECT)] if altered.header else []
    return rows + [_row(commit, patch.path, alteration) for alteration in altered.sections]


def _row(commit: str, path: str, alteration: SectionAlteration) -> store.SectionRow:
    former = alteration.former_trail if alteration.effect == RETITLED else None
    return store.SectionRow(commit, path, alteration.trail, alteration.effect, former)


COMMITS_PER_READ = 200  # the commits whose file texts are held at once: memory stays flat however long the history


def section_rows(root: Path, head: str, since: str | None) -> list[store.SectionRow]:
    """Every section each commit `head` reaches and `since` does not altered in a Markdown file other than a Change
    record: one `git log`, and one `git cat-file` for each run of `COMMITS_PER_READ` commits."""
    patches = git_state.markdown_patches(root, head, since)
    if patches is None:
        raise KernelError(f"git could not read the patches of {head}, which the index of the sections commits altered needs")
    parsed = [(commit, [p for p in parse_patch(patch) if not is_change_record_path(p.path)]) for commit, patch in patches.items()]
    rows: list[store.SectionRow] = []
    for start in range(0, len(parsed), COMMITS_PER_READ):
        run = parsed[start : start + COMMITS_PER_READ]
        texts = read_blobs(root, _blobs(file for _, files in run for file in files))
        rows += [row for commit, files in run for file in files for row in _rows(commit, file, texts)]
    return rows


def _blobs(files: Iterable[FilePatch]) -> set[str]:
    return {blob for file in files for blob in (file.old_blob, file.new_blob) if blob}


def row_label(row: store.SectionRow) -> str:
    """How one row is named to a reader: a section as `section_label` names it, or the header, or the whole file."""
    if row.trail is None:
        return "the header" if row.effect == HEADER_EFFECT else f"the whole file ({row.effect})"
    return section_label(SectionAlteration(row.trail, row.effect, row.former_trail))


def labels_by_path(rows: Iterable[store.SectionRow]) -> dict[str, list[str]]:
    """Each path's section labels, each once, in the order found."""
    found: dict[str, list[str]] = {}
    for row in rows:
        listed = found.setdefault(row.path, [])
        label = row_label(row)
        if label not in listed:
            listed.append(label)
    return found


CHANGE_KIND = "change"


def sections_by_change(conn: sqlite3.Connection, documents: Iterable[store.Document]) -> dict[int, dict[str, list[str]]]:
    """For each Change shown, the sections its commits altered, by path: two queries for every Change at once."""
    changes = {str(d.document_uuid): d.file_id for d in documents if d.kind == CHANGE_KIND and d.document_uuid}
    if not changes:
        return {}
    commits = store.commits_of_changes(conn, changes)
    owners: dict[str, list[int]] = {}
    for commit in commits:
        owners.setdefault(commit.commit_id, []).append(changes[commit.change_uuid])
    rows: dict[int, list[store.SectionRow]] = {}
    for row in store.sections_of_commits(conn, owners):
        for file_id in owners[row.commit_id]:
            rows.setdefault(file_id, []).append(row)
    return {file_id: labels_by_path(found) for file_id, found in rows.items()}


def changes_by_section(conn: sqlite3.Connection, documents: Iterable[store.Document]) -> dict[int, dict[str, list[str]]]:
    """For each living document shown (a standard among them), each section it still has with the Changes whose commits
    altered it, newest first, under any path the file had: three queries for every document at once."""
    living = {d.path: d for d in documents if d.status and d.kind != CHANGE_KIND}
    if not living:
        return {}
    found = store.path_commits(conn, [(path, path) for path in living])
    rows: dict[tuple[str, str], list[store.SectionRow]] = {}
    for row in store.sections_of_commits(conn, {commit.commit_id for commit in found}):
        if row.trail:
            rows.setdefault((row.commit_id, row.path), []).append(row)
    current = {d.file_id: {span.heading for span in spans} for d in living.values() for spans in [store.sections_of(conn, d.file_id)]}
    by_document: dict[int, dict[str, list[str]]] = {}
    for commit in found:
        document = living[commit.subject]
        if commit.change_uuid is None:
            continue
        for row in rows.get((commit.commit_id, commit.path), []):
            if row.trail and row.trail[-1] in current[document.file_id]:
                listed = by_document.setdefault(document.file_id, {}).setdefault(" ".join(f"§ {h}" for h in row.trail), [])
                if commit.change_uuid not in listed:
                    listed.append(commit.change_uuid)
    return by_document
