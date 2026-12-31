"""Bringing the version index up to date with the default branch's first-parent line.

A document's versions are its states on that line: each first-parent commit that changed the document's text makes one,
read against its first parent, so a pull request merged by merge commit makes at most one version of each document however
many commits it holds. A move alone changes no text and makes none. Each version lists the Changes whose commits made
it: the commits the first-parent commit brought onto the line that touched the document, by their trailers, and a merge
among them that resolved conflicts, by the trailers it names for each document it resolved. A Change is
placed at the first-parent commit where its record first appears, and what it declares there is its effect, so editing
a Change record after it merged changes nothing counted (the edit is reported instead).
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
    document_uuid_of,
    is_change_record_path,
)
from convergence_engine_kernel.versions.history import NULL_BLOB, CommitChanges, HistoryUnavailable, LineCommit, PathChange, TrailedMerge
from convergence_engine_kernel.versions.merge_resolutions import merge_resolution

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


def _is_document_candidate(path: str) -> bool:
    return path.endswith(".md") and not is_change_record_path(path)


def needed_blobs(first_parent: list[CommitChanges], own: list[CommitChanges]) -> frozenset[str]:
    """Every blob the catch-up reads: each Change record as it appears, each Markdown file a first-parent commit changes,
    on both sides, and each Markdown file a commit touches."""
    blobs = {change.new_blob for entry in first_parent for change in entry.paths if is_change_record_path(change.path)}
    for entry in first_parent:
        for change in entry.paths:
            if _is_document_candidate(change.path) and not is_backlog_item_path(change.path):
                blobs.update((change.old_blob, change.new_blob))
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
    """Each document each commit touched, with the Change it names.

    A commit with no `Change-UUID` trailer belongs to the Changes whose records it adds (a squash commit); with none, it
    names no Change.
    """
    rows: list[store.TouchRow] = []
    for entry in own:
        added = [declaration for _, declaration in _declarations_added(entry, texts)] if not entry.change_uuids else []
        for change in entry.paths:
            if not _is_document_candidate(change.path):
                continue
            document_uuid = document_uuid_of(texts.get(_blob_of(change), ""))
            if document_uuid is None:
                continue
            rows.extend(store.TouchRow(entry.commit, owner, document_uuid, change.path) for owner in _owners(entry, added, document_uuid))
    return rows


def _owners(entry: CommitChanges, added: list[ChangeDeclaration], document_uuid: str) -> tuple[str | None, ...]:
    """The Changes a commit's touch of a document belongs to: its trailers; for a squash, which keeps none, those of the
    Changes it adds that cover the document, else all it adds; else none."""
    if entry.change_uuids:
        return entry.change_uuids
    covering = tuple(d.change_uuid for d in added if any(item.document_uuid == document_uuid for item in d.covered))
    return covering or tuple(d.change_uuid for d in added) or (None,)


def resolution_rows(root: Path, merges: list[TrailedMerge]) -> list[store.TouchRow]:
    """Each document each merge that resolved conflicts resolved, with each Change it names by trailer whose commits
    touched that document: what such a merge adds to the version it makes. A clean merge names no Change, so adds none."""
    resolved = {merge.commit: merge_resolution(root, merge.parents, merge.tree) for merge in merges}
    specs = {f"{merge.commit}:{path}" for merge in merges for path in resolved[merge.commit].changes_by_path}
    specs |= {f"{merge.parents[0]}:{path}" for merge in merges for path in resolved[merge.commit].changes_by_path}
    texts = history.read_blobs(root, (spec for spec in specs if _is_document_candidate(spec.partition(":")[2])))
    rows: list[store.TouchRow] = []
    for merge in merges:
        for path, changes in resolved[merge.commit].changes_by_path.items():
            text = texts.get(f"{merge.commit}:{path}") or texts.get(f"{merge.parents[0]}:{path}", "")
            document_uuid = document_uuid_of(text) if _is_document_candidate(path) else None
            if document_uuid is not None:
                rows.extend(store.TouchRow(merge.commit, owner, document_uuid, path) for owner in merge.change_uuids if owner in changes)
    return rows


def landed_by(line: list[LineCommit], parents: dict[str, tuple[str, ...]]) -> dict[str, str]:
    """Each commit in the range, to the first-parent commit that brought it onto the line: itself for a commit on the
    line, else the merge whose second side first reaches it. Read oldest first, so a commit an earlier merge brought is
    never claimed by a later one."""
    landing: dict[str, str] = {}
    for entry in line:
        landing[entry.commit] = entry.commit
        waiting = list(parents.get(entry.commit, ())[1:])
        while waiting:
            commit = waiting.pop()
            if commit in landing or commit not in parents:
                continue
            landing[commit] = entry.commit
            waiting.extend(parents[commit])
    return landing


def _document_sides(entry: CommitChanges, texts: dict[str, str]) -> dict[str, tuple[set[str], set[str], str]]:
    """For each document a first-parent commit changed: its blobs before, its blobs after, and its path after."""
    sides: dict[str, tuple[set[str], set[str], str]] = {}
    for change in entry.paths:
        if not _is_document_candidate(change.path) or is_backlog_item_path(change.path):
            continue
        for blob, after in ((change.old_blob, False), (change.new_blob, True)):
            document_uuid = document_uuid_of(texts.get(blob, "")) if blob != NULL_BLOB else None
            if document_uuid is None:
                continue
            before_blobs, after_blobs, _ = sides.setdefault(document_uuid, (set(), set(), change.path))
            (after_blobs if after else before_blobs).add(blob)
            if after:
                sides[document_uuid] = (before_blobs, after_blobs, change.path)
    return sides


def landing_rows(
    first_parent: list[CommitChanges], seq_of: dict[str, int], landing: dict[str, str], touches: list[store.TouchRow], texts: dict[str, str]
) -> list[store.LandingRow]:
    """Each version each first-parent commit made: a document whose text it changed, with the Changes whose commits, among
    those it brought onto the line, touched the document. `touches` holds a resolving merge's rows beside the commits'."""
    makers: dict[tuple[str, str], set[str]] = {}
    for touch in touches:
        if touch.change_uuid is not None and touch.commit_id in landing:
            makers.setdefault((landing[touch.commit_id], touch.document_uuid), set()).add(touch.change_uuid)
    rows = []
    for entry in first_parent:
        for document_uuid, (before, after, path) in sorted(_document_sides(entry, texts).items()):
            if after and after != before:
                changes = tuple(sorted(makers.get((entry.commit, document_uuid), set())))
                rows.append(store.LandingRow(seq_of[entry.commit], document_uuid, path, changes))
    return rows


def backlog_items_among(conn: sqlite3.Connection, document_uuids: Iterable[str]) -> frozenset[str]:
    """The documents among those given that a commit touched as backlog items: a backlog item takes no version, whatever
    else its Change covers (guideline:versioning § A Document's Number)."""
    paths = store.document_paths(conn, document_uuids)
    return frozenset(document_uuid for document_uuid, at in paths.items() if any(is_backlog_item_path(path) for path in at))


def uncounted_documents(conn: sqlite3.Connection, declaration: ChangeDeclaration) -> frozenset[str]:
    """The documents a Change covers of which it makes no version: its backlog items."""
    return backlog_items_among(conn, (item.document_uuid for item in declaration.covered))


def _document_appearances(
    conn: sqlite3.Connection, first_parent: list[CommitChanges], seq_of: dict[str, int], texts: dict[str, str]
) -> None:
    for entry in first_parent:
        seq = seq_of[entry.commit]
        for path, declaration in _declarations_added(entry, texts):
            if store.change_seq(conn, declaration.change_uuid) is None:
                covered = [(item.document_uuid, item.effect) for item in declaration.covered]
                store.insert_change(conn, declaration.change_uuid, seq, path, covered, uncounted_documents(conn, declaration))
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
    """Add the line commits after `since`, the Changes they bring and the documents their commits touch; return the new tip's seq."""
    first_parent = history.first_parent_changes(root, tip, since)
    own = history.own_commit_changes(root, tip, since)
    texts = _read_texts(root, tip, since, needed_blobs(first_parent, own))
    seq = store.last_seq(conn)
    seq_of = {}
    for commit in line:
        seq += 1
        store.insert_line_commit(conn, seq, commit.commit, commit.committed_at)
        seq_of[commit.commit] = seq
    touches = touch_rows(own, texts)
    store.insert_touches(conn, touches)
    landing = landed_by(line, history.commit_parents(root, tip, since))
    resolutions = resolution_rows(root, history.trailed_merges(root, tip, since))
    store.insert_resolutions(conn, [(seq_of[landing[row.commit_id]], row) for row in resolutions if row.commit_id in landing])
    store.insert_landings(conn, landing_rows(first_parent, seq_of, landing, [*touches, *resolutions], texts))
    _document_appearances(conn, first_parent, seq_of, texts)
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
    """An index of one pull request's range alone, held in memory: its Changes and the documents its commits touch.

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
    _declare_resolved_changes_from_before(conn, root, base_commit)
    return VersionIndex(conn=conn, branch_ref=f"{base}..{head}", tip=head_commit, tip_seq=tip_seq)


def _declare_resolved_changes_from_before(conn: sqlite3.Connection, root: Path, base_commit: str) -> None:
    """What each Change merged before the range, that a resolving merge in it names, declares at the base: so the version
    the merge makes lists it with its effect. It stays no Change of the range."""
    outside = store.resolved_changes_outside(conn)
    if not outside:
        return
    for declaration in _declarations_at(root, base_commit):
        if declaration.change_uuid in outside:
            covered = [(item.document_uuid, item.effect) for item in declaration.covered]
            store.insert_covered_outside(conn, declaration.change_uuid, covered, uncounted_documents(conn, declaration))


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
        covered = [(item.document_uuid, item.effect) for item in declaration.covered]
        store.replace_covered(pull_request.conn, declaration.change_uuid, covered, uncounted_documents(pull_request.conn, declaration))
    store.clear_change_edits(pull_request.conn)
    return pull_request
