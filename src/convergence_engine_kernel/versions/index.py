"""Bringing the version index up to date with the default branch's first-parent line.

Counts are per Change, never per commit: a Change is placed at the first-parent commit where its record first
appears, and what it declares there is what counts. So a request merged by merge commit, by rebase or by squash
counts once, and editing a Change record after it merged changes no count (the edit is reported instead).
"""

import contextlib
import sqlite3
from collections.abc import Generator, Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.backlog_only import is_backlog_item_path
from convergence_engine_kernel.versions import history, store
from convergence_engine_kernel.versions.change_records import (
    CHANGE_RECORDS_DIRECTORY,
    ChangeDeclaration,
    change_declaration,
    is_change_record_path,
    record_uuid_of,
)
from convergence_engine_kernel.versions.history import NULL_BLOB, CommitChanges, HistoryUnavailable, LineCommit, PathChange

FALLBACK_DEFAULT_BRANCH = "refs/heads/main"
SHALLOW_REFUSAL = (
    "this clone is shallow, so its history is incomplete and every count would be wrong: run `git fetch --unshallow`, then try again"
)


@dataclass(frozen=True)
class VersionIndex:
    conn: sqlite3.Connection
    branch_ref: str
    tip: str
    tip_seq: int


def default_branch_ref(root: Path, branch: str | None) -> str:
    """The branch whose first-parent line is counted: the one named, else the fetched default, else main."""
    if branch:
        return branch
    return history.remote_default_branch(root) or FALLBACK_DEFAULT_BRANCH


def _blob_of(change: PathChange) -> str:
    return change.old_blob if change.status == "D" else change.new_blob


def _is_record_candidate(path: str) -> bool:
    return path.endswith(".md") and not is_change_record_path(path)


def needed_blobs(first_parent: list[CommitChanges], own: list[CommitChanges]) -> frozenset[str]:
    """Every blob the catch-up reads: each Change record as it appears, and each Markdown file a commit touches."""
    blobs = {change.new_blob for entry in first_parent for change in entry.paths if is_change_record_path(change.path)}
    for entry in own:
        blobs.update(_blob_of(change) for change in entry.paths if change.path.endswith(".md"))
    return frozenset(blobs - {NULL_BLOB})


def _declarations_added(entry: CommitChanges, texts: dict[str, str]) -> list[tuple[str, ChangeDeclaration]]:
    found = []
    for change in entry.paths:
        if is_change_record_path(change.path) and change.status != "D" and change.new_blob in texts:
            declaration = change_declaration(texts[change.new_blob])
            if declaration is not None:
                found.append((change.path, declaration))
    return found


def touch_rows(own: list[CommitChanges], texts: dict[str, str]) -> list[store.TouchRow]:
    """Each record each commit touched, with the Change it names.

    A commit with no `Change-UUID` trailer belongs to the Changes whose records it adds (a squash commit); with none, it
    names no Change.
    """
    rows: list[store.TouchRow] = []
    for entry in own:
        owners: tuple[str | None, ...] = entry.change_uuids or tuple(
            declaration.change_uuid for _, declaration in _declarations_added(entry, texts)
        )
        for change in entry.paths:
            if not _is_record_candidate(change.path):
                continue
            record_uuid = record_uuid_of(texts.get(_blob_of(change), ""))
            if record_uuid is None:
                continue
            rows.extend(store.TouchRow(entry.commit, owner, record_uuid, change.path) for owner in owners or (None,))
    return rows


def backlog_items_among(conn: sqlite3.Connection, record_uuids: Iterable[str]) -> frozenset[str]:
    """The records among those given that a commit touched as backlog items: a backlog item takes no version, whatever
    else its Change covers (guideline:versioning § A Record's Number)."""
    paths = store.record_paths(conn, record_uuids)
    return frozenset(record_uuid for record_uuid, at in paths.items() if any(is_backlog_item_path(path) for path in at))


def uncounted_records(conn: sqlite3.Connection, declaration: ChangeDeclaration) -> frozenset[str]:
    """The records a Change covers of which it makes no version: its backlog items."""
    return backlog_items_among(conn, (item.record_uuid for item in declaration.covered))


def _record_appearances(conn: sqlite3.Connection, first_parent: list[CommitChanges], seq_of: dict[str, int], texts: dict[str, str]) -> None:
    for entry in first_parent:
        seq = seq_of[entry.commit]
        for path, declaration in _declarations_added(entry, texts):
            if store.change_seq(conn, declaration.change_uuid) is None:
                covered = [(item.record_uuid, item.effect) for item in declaration.covered]
                store.insert_change(conn, declaration.change_uuid, seq, path, covered, uncounted_records(conn, declaration))
            else:
                store.insert_change_edit(conn, declaration.change_uuid, seq, path)


def _read_texts(root: Path, tip: str, since: str | None, blobs: frozenset[str]) -> dict[str, str]:
    """The blobs' texts; a clone without file contents first fetches the missing ones in one request."""
    remote = history.promisor_remote(root)
    if remote is not None:
        missing = history.missing_objects(root, tip, since) & blobs
        if missing:
            history.fetch_objects(root, remote, missing)
    return history.read_blobs(root, blobs)


def ingest(conn: sqlite3.Connection, root: Path, tip: str, since: str | None, line: list[LineCommit]) -> int:
    """Add the line commits after `since`, the Changes they bring and the records their commits touch; return the new tip's seq."""
    first_parent = history.first_parent_changes(root, tip, since)
    own = history.own_commit_changes(root, tip, since)
    texts = _read_texts(root, tip, since, needed_blobs(first_parent, own))
    seq = store.last_seq(conn)
    seq_of = {}
    for commit in line:
        seq += 1
        store.insert_line_commit(conn, seq, commit.commit, commit.committed_at)
        seq_of[commit.commit] = seq
    store.insert_touches(conn, touch_rows(own, texts))
    _record_appearances(conn, first_parent, seq_of, texts)
    return seq


def _open_store(path: Path) -> sqlite3.Connection:
    """The index file, created when absent; deleted and created again when damaged or of another format."""
    conn = store.connect(path)
    try:
        current = store.stored_format(conn)
    except sqlite3.DatabaseError:
        current = "damaged"
    if current == store.INDEX_FORMAT:
        return conn
    if current is not None:
        conn.close()
        path.unlink(missing_ok=True)
        for suffix in ("-wal", "-shm", "-journal"):
            path.with_name(path.name + suffix).unlink(missing_ok=True)
        conn = store.connect(path)
    conn.execute("BEGIN IMMEDIATE")
    if store.stored_format(conn) is None:
        store.create_tables(conn)
    conn.execute("COMMIT")
    return conn


def _starting_point(conn: sqlite3.Connection, root: Path, branch_ref: str, tip: str, rebuild: bool) -> str | None:
    """Where the catch-up starts: the stored tip when it is still an ancestor of the branch; else nothing, from scratch."""
    stored_tip = store.meta(conn, "tip_commit")
    if not rebuild and store.meta(conn, "branch_ref") == branch_ref and stored_tip and history.is_ancestor(root, stored_tip, tip):
        return stored_tip
    store.clear_rows(conn)
    return None


@contextlib.contextmanager
def _write_transaction(conn: sqlite3.Connection) -> Generator[None]:
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def refresh(root: Path, branch: str | None = None, rebuild: bool = False) -> VersionIndex:
    """The index, caught up with the default branch's first-parent line (rebuilt in full when asked or when needed).

    Refuses a shallow clone. One writer at a time: a second session waits for the first, then finds nothing to add.
    """
    if history.is_shallow(root):
        raise HistoryUnavailable(SHALLOW_REFUSAL)
    branch_ref = default_branch_ref(root, branch)
    tip = history.resolve_commit(root, branch_ref)
    if tip is None:
        raise HistoryUnavailable(f"the default branch {branch_ref} has no commit here: fetch it, or name the branch with --branch")
    conn = _open_store(store.index_path(history.common_git_directory(root)))
    with _write_transaction(conn):
        if store.meta(conn, "tip_commit") != tip or store.meta(conn, "branch_ref") != branch_ref or rebuild:
            since = _starting_point(conn, root, branch_ref, tip, rebuild)
            line = history.first_parent_line(root, tip, since)
            ingest(conn, root, tip, since, line)
            store.set_meta(conn, "tip_commit", tip)
            store.set_meta(conn, "branch_ref", branch_ref)
        tip_seq = store.last_seq(conn)
    return VersionIndex(conn=conn, branch_ref=branch_ref, tip=tip, tip_seq=tip_seq)


def range_index(root: Path, base: str, head: str) -> VersionIndex:
    """An index of one pull request's range alone, held in memory: its Changes and the records its commits touch.

    Fails closed when the range cannot be read whole: an unknown base or head, or a shallow boundary inside the range.
    """
    base_commit, head_commit = history.resolve_commit(root, base), history.resolve_commit(root, head)
    if base_commit is None or head_commit is None:
        raise HistoryUnavailable(f"the range {base}..{head} is not in this clone: fetch the pull request's range and its base")
    if history.shallow_commits_in_range(root, head_commit, base_commit):
        raise HistoryUnavailable(f"the range {base}..{head} crosses this clone's shallow boundary: fetch it whole")
    conn = sqlite3.connect(":memory:", isolation_level=None)
    store.create_tables(conn)
    line = history.first_parent_line(root, head_commit, base_commit)
    tip_seq = ingest(conn, root, head_commit, base_commit, line)
    return VersionIndex(conn=conn, branch_ref=f"{base}..{head}", tip=head_commit, tip_seq=tip_seq)


def _declarations_at(root: Path, commit: str) -> list[ChangeDeclaration]:
    """What each Change record in a commit's tree declares."""
    blobs = {path: blob for path, blob in history.tree_blobs(root, commit, CHANGE_RECORDS_DIRECTORY).items() if is_change_record_path(path)}
    texts = history.read_blobs(root, blobs.values())
    declarations = (change_declaration(texts.get(blob, "")) for blob in blobs.values())
    return [declaration for declaration in declarations if declaration is not None]


def pull_request_index(root: Path, base: str, head: str) -> VersionIndex:
    """The range index of a pull request not yet merged, where every Change is still a draft: each declares what its
    record says at the head, and editing a Change record in the range is no finding. Once merged, a Change is sealed
    where it first reached the line (`range_index`, `refresh`)."""
    pull_request = range_index(root, base, head)
    for declaration in _declarations_at(root, pull_request.tip):
        covered = [(item.record_uuid, item.effect) for item in declaration.covered]
        store.replace_covered(pull_request.conn, declaration.change_uuid, covered, uncounted_records(pull_request.conn, declaration))
    store.clear_change_edits(pull_request.conn)
    return pull_request
