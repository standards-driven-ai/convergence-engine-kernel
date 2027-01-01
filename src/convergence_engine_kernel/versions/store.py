"""SQLite effects for the version index: open it, write rows, read rows. No decisions about what to count.

The index is a local cache in the clone's shared git directory, so every worktree uses one copy. It is never committed,
may be deleted at any time, and is rebuilt from history alone. Its own format mark (`INDEX_FORMAT`) names its file and is
compared on open; a mismatch or a damaged file means delete and rebuild.
"""

import json
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

INDEX_DIRECTORY = "convergence-engine"
INDEX_FORMAT = "6"  # a local cache's own mark: raised when the tables change, and the index is rebuilt on a mismatch
# Named by its format, so worktrees of one clone running kernels of different formats each keep their own index and
# never delete one another's while it is open.
INDEX_FILE = f"versions-{INDEX_FORMAT}.sqlite"
BUSY_TIMEOUT_SECONDS = 30

TABLES = (
    "CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    "CREATE TABLE line_commits (seq INTEGER PRIMARY KEY, commit_id TEXT NOT NULL UNIQUE, committed_at INTEGER NOT NULL)",
    "CREATE INDEX line_commits_by_time ON line_commits (committed_at)",
    "CREATE TABLE changes (change_uuid TEXT PRIMARY KEY, seq INTEGER NOT NULL, path TEXT NOT NULL)",
    """CREATE TABLE covered (
        change_uuid TEXT NOT NULL, document_uuid TEXT NOT NULL, effect TEXT NOT NULL, seq INTEGER NOT NULL, counted INTEGER NOT NULL)""",
    "CREATE INDEX covered_by_document ON covered (document_uuid, seq)",
    "CREATE INDEX covered_by_change ON covered (change_uuid)",
    "CREATE TABLE change_edits (change_uuid TEXT NOT NULL, seq INTEGER NOT NULL, path TEXT NOT NULL)",
    """CREATE TABLE touches (
        commit_id TEXT NOT NULL, change_uuid TEXT, document_uuid TEXT NOT NULL, path TEXT NOT NULL)""",
    "CREATE INDEX touches_by_change ON touches (change_uuid)",
    "CREATE INDEX touches_by_document ON touches (document_uuid)",
    # A merge that resolved conflicts: each document it resolved, each Change it names that touched it, and the version it made.
    """CREATE TABLE resolutions (
        seq INTEGER NOT NULL, commit_id TEXT NOT NULL, change_uuid TEXT NOT NULL, document_uuid TEXT NOT NULL, path TEXT NOT NULL)""",
    "CREATE INDEX resolutions_by_document ON resolutions (document_uuid, seq)",
    # A version: a commit on the line that changed a document's text, and the Changes whose commits made that text.
    "CREATE TABLE landings (seq INTEGER NOT NULL, document_uuid TEXT NOT NULL, path TEXT NOT NULL, PRIMARY KEY (document_uuid, seq))",
    "CREATE TABLE landing_changes (seq INTEGER NOT NULL, document_uuid TEXT NOT NULL, change_uuid TEXT NOT NULL)",
    "CREATE INDEX landing_changes_by_document ON landing_changes (document_uuid, seq)",
)
DATA_TABLES = ("line_commits", "changes", "covered", "change_edits", "touches", "resolutions", "landings", "landing_changes")


@dataclass(frozen=True)
class CoveredRow:
    change_uuid: str
    document_uuid: str
    effect: str
    seq: int


@dataclass(frozen=True)
class TouchRow:
    commit_id: str
    change_uuid: str | None
    document_uuid: str
    path: str


def index_path(common_git_directory: Path) -> Path:
    return common_git_directory / INDEX_DIRECTORY / INDEX_FILE


def connect(path: Path) -> sqlite3.Connection:
    """Autocommit, so the caller's BEGIN IMMEDIATE makes it the one writer; others wait up to the busy timeout."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=BUSY_TIMEOUT_SECONDS, isolation_level=None)
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_SECONDS * 1000}")
    return conn


def stored_format(conn: sqlite3.Connection) -> str | None:
    """The index's format mark; None for an empty file. Raises sqlite3.DatabaseError when the file is damaged."""
    if not conn.execute("SELECT count(*) FROM sqlite_master WHERE name = 'meta'").fetchone()[0]:
        return None
    row = conn.execute("SELECT value FROM meta WHERE key = 'index_format'").fetchone()
    return str(row[0]) if row else None


def create_tables(conn: sqlite3.Connection) -> None:
    for statement in TABLES:
        conn.execute(statement)
    set_meta(conn, "index_format", INDEX_FORMAT)


def clear_rows(conn: sqlite3.Connection) -> None:
    for table in DATA_TABLES:
        conn.execute(f"DELETE FROM {table}")
    conn.execute("DELETE FROM meta WHERE key != 'index_format'")


def meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return str(row[0]) if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute("INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value", (key, value))


def last_seq(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT coalesce(max(seq), 0) FROM line_commits").fetchone()[0])


def insert_line_commit(conn: sqlite3.Connection, seq: int, commit_id: str, committed_at: int) -> None:
    conn.execute("INSERT INTO line_commits (seq, commit_id, committed_at) VALUES (?, ?, ?)", (seq, commit_id, committed_at))


def _insert_covered(
    conn: sqlite3.Connection, change_uuid: str, seq: int, covered: Iterable[tuple[str, str]], uncounted: frozenset[str]
) -> None:
    conn.executemany(
        "INSERT INTO covered (change_uuid, document_uuid, effect, seq, counted) VALUES (?, ?, ?, ?, ?)",
        [(change_uuid, document_uuid, effect, seq, int(document_uuid not in uncounted)) for document_uuid, effect in covered],
    )


def replace_covered(
    conn: sqlite3.Connection, change_uuid: str, covered: Iterable[tuple[str, str]], uncounted: frozenset[str] = frozenset()
) -> None:
    """A Change's declared documents, replaced by those its record now declares, at the seq it first reached the line.
    `uncounted` are the documents it makes no version of (its backlog items)."""
    seq = change_seq(conn, change_uuid)
    if seq is None:
        return
    conn.execute("DELETE FROM covered WHERE change_uuid = ?", (change_uuid,))
    _insert_covered(conn, change_uuid, seq, covered, uncounted)


def change_seq(conn: sqlite3.Connection, change_uuid: str) -> int | None:
    row = conn.execute("SELECT seq FROM changes WHERE change_uuid = ?", (change_uuid,)).fetchone()
    return int(row[0]) if row else None


def insert_change(
    conn: sqlite3.Connection,
    change_uuid: str,
    seq: int,
    path: str,
    covered: Iterable[tuple[str, str]],
    uncounted: frozenset[str] = frozenset(),
) -> None:
    conn.execute("INSERT INTO changes (change_uuid, seq, path) VALUES (?, ?, ?)", (change_uuid, seq, path))
    _insert_covered(conn, change_uuid, seq, covered, uncounted)


def insert_change_edit(conn: sqlite3.Connection, change_uuid: str, seq: int, path: str) -> None:
    conn.execute("INSERT INTO change_edits (change_uuid, seq, path) VALUES (?, ?, ?)", (change_uuid, seq, path))


def clear_change_edits(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM change_edits")


def insert_touches(conn: sqlite3.Connection, rows: Iterable[TouchRow]) -> None:
    conn.executemany(
        "INSERT INTO touches (commit_id, change_uuid, document_uuid, path) VALUES (?, ?, ?, ?)",
        [(row.commit_id, row.change_uuid, row.document_uuid, row.path) for row in rows],
    )


def insert_resolutions(conn: sqlite3.Connection, rows: Iterable[tuple[int, TouchRow]]) -> None:
    """A resolving merge's rows, each with where on the line the version it made began."""
    conn.executemany(
        "INSERT INTO resolutions (seq, commit_id, change_uuid, document_uuid, path) VALUES (?, ?, ?, ?, ?)",
        [(seq, row.commit_id, row.change_uuid, row.document_uuid, row.path) for seq, row in rows],
    )


def document_resolutions(conn: sqlite3.Connection, document_uuid: str) -> list[tuple[int, TouchRow]]:
    """Each resolving merge's row for the document, with the version it made, oldest first."""
    query = "SELECT seq, commit_id, change_uuid, document_uuid, path FROM resolutions WHERE document_uuid = ? ORDER BY seq, rowid"
    return [(int(s), TouchRow(str(c), str(u), str(r), str(p))) for s, c, u, r, p in conn.execute(query, (document_uuid,))]


OUTSIDE_SEQ = 0  # before the range's first line commit: where a range index holds what a Change merged earlier declares


def resolved_changes_outside(conn: sqlite3.Connection) -> frozenset[str]:
    """The Changes a resolving merge names whose records did not reach the line in the index."""
    query = "SELECT DISTINCT change_uuid FROM resolutions WHERE change_uuid NOT IN (SELECT change_uuid FROM changes)"
    return frozenset(str(row[0]) for row in conn.execute(query))


def insert_covered_outside(
    conn: sqlite3.Connection, change_uuid: str, covered: Iterable[tuple[str, str]], uncounted: frozenset[str] = frozenset()
) -> None:
    """What a Change merged before a range declares, for the effects a version in the range lists; it adds no Change."""
    _insert_covered(conn, change_uuid, OUTSIDE_SEQ, covered, uncounted)


@dataclass(frozen=True)
class LandingRow:
    seq: int
    document_uuid: str
    path: str
    change_uuids: tuple[str, ...]  # the Changes whose commits made this text; none for history before Changes


def insert_landings(conn: sqlite3.Connection, rows: Iterable[LandingRow]) -> None:
    rows = list(rows)
    conn.executemany("INSERT INTO landings (seq, document_uuid, path) VALUES (?, ?, ?)", [(r.seq, r.document_uuid, r.path) for r in rows])
    conn.executemany(
        "INSERT INTO landing_changes (seq, document_uuid, change_uuid) VALUES (?, ?, ?)",
        [(row.seq, row.document_uuid, change_uuid) for row in rows for change_uuid in row.change_uuids],
    )


def landings_many(conn: sqlite3.Connection, document_uuids: Iterable[str]) -> dict[str, list[int]]:
    """For each document, where on the line each of its versions began, oldest first: one query."""
    wanted = set(document_uuids)
    found: dict[str, list[int]] = {document_uuid: [] for document_uuid in wanted}
    query = f"SELECT document_uuid, seq FROM landings WHERE document_uuid {IN_SET} ORDER BY seq"
    for document_uuid, seq in conn.execute(query, (_json_set(wanted),)):
        found[str(document_uuid)].append(int(seq))
    return found


def landing_paths(conn: sqlite3.Connection, document_uuid: str) -> dict[int, str]:
    """Where on the line each version of the document began, to the document's path there."""
    return {int(seq): str(path) for seq, path in conn.execute("SELECT seq, path FROM landings WHERE document_uuid = ?", (document_uuid,))}


def line_seq(conn: sqlite3.Connection, commit_id: str) -> int | None:
    row = conn.execute("SELECT seq FROM line_commits WHERE commit_id = ?", (commit_id,)).fetchone()
    return int(row[0]) if row else None


def line_commit_at(conn: sqlite3.Connection, seq: int) -> tuple[str, int] | None:
    row = conn.execute("SELECT commit_id, committed_at FROM line_commits WHERE seq = ?", (seq,)).fetchone()
    return (str(row[0]), int(row[1])) if row else None


def newest_seq_at_or_before(conn: sqlite3.Connection, timestamp: int) -> int | None:
    row = conn.execute("SELECT max(seq) FROM line_commits WHERE committed_at <= ?", (timestamp,)).fetchone()
    return int(row[0]) if row and row[0] is not None else None


@dataclass(frozen=True)
class ChangeSinceRow:
    seq: int
    commit_id: str
    committed_at: int
    change_uuid: str
    effect: str
    path: str  # the Change record's path where it reached the line
    counted: bool = True  # False where the Change makes no version of the document (a backlog item)


UNDECLARED_EFFECT = "undeclared"  # a Change whose commits changed a document its covers_documents does not name
IN_SET = "IN (SELECT value FROM json_each(?))"  # a whole set passed as one JSON array, so one query reads it


def _json_set(values: Iterable[object]) -> str:
    return json.dumps(sorted(set(values), key=str))


def document_changes_many(conn: sqlite3.Connection, document_uuids: Iterable[str]) -> dict[str, list[ChangeSinceRow]]:
    """For each document, every Change listed against it on the line, oldest first: each Change whose commits made one of its
    versions, at that version, with the effect it declares (`undeclared` where it declares none); and each Change that
    declares the document without its commits touching it (a supersession), where its record reached the line. One query
    however many documents."""
    query = f"""SELECT lc.document_uuid, lc.seq, commit_id, committed_at, lc.change_uuid, coalesce(covered.effect, ?),
            coalesce(changes.path, ''), coalesce(covered.counted, 1)
        FROM landing_changes AS lc JOIN line_commits ON line_commits.seq = lc.seq
        LEFT JOIN covered ON covered.change_uuid = lc.change_uuid AND covered.document_uuid = lc.document_uuid
        LEFT JOIN changes ON changes.change_uuid = lc.change_uuid
        WHERE lc.document_uuid {IN_SET}
        UNION ALL
        SELECT covered.document_uuid, covered.seq, commit_id, committed_at, covered.change_uuid, effect, changes.path, counted
        FROM covered JOIN line_commits ON line_commits.seq = covered.seq JOIN changes ON changes.change_uuid = covered.change_uuid
        WHERE covered.document_uuid {IN_SET} AND NOT EXISTS (SELECT 1 FROM landing_changes AS l
            WHERE l.document_uuid = covered.document_uuid AND l.change_uuid = covered.change_uuid)
        ORDER BY 2, 5"""
    wanted = set(document_uuids)
    found: dict[str, list[ChangeSinceRow]] = {document_uuid: [] for document_uuid in wanted}
    as_json = _json_set(wanted)
    for r, s, c, t, u, e, p, n in conn.execute(query, (UNDECLARED_EFFECT, as_json, as_json)):
        found[str(r)].append(ChangeSinceRow(int(s), str(c), int(t), str(u), str(e), str(p), bool(n)))
    return found


def known_documents(conn: sqlite3.Connection, document_uuids: Iterable[str]) -> set[str]:
    """The documents among those given that the line holds any history of: one query."""
    query = f"""SELECT document_uuid FROM covered WHERE document_uuid {IN_SET}
        UNION SELECT document_uuid FROM touches WHERE document_uuid {IN_SET}
        UNION SELECT document_uuid FROM landings WHERE document_uuid {IN_SET}"""
    wanted = _json_set(document_uuids)
    return {str(row[0]) for row in conn.execute(query, (wanted, wanted, wanted))}


def line_commits_at(conn: sqlite3.Connection, seqs: Iterable[int]) -> dict[int, tuple[str, int]]:
    """The commit at each position on the line, with when it was made: one query."""
    query = f"SELECT seq, commit_id, committed_at FROM line_commits WHERE seq {IN_SET}"
    return {int(s): (str(c), int(t)) for s, c, t in conn.execute(query, (_json_set(seqs),))}


def merged_changes(conn: sqlite3.Connection, change_uuids: Iterable[str]) -> set[str]:
    """The Changes among those given that reached the line: one query."""
    query = f"SELECT change_uuid FROM changes WHERE change_uuid {IN_SET}"
    return {str(row[0]) for row in conn.execute(query, (_json_set(change_uuids),))}


def document_is_known(conn: sqlite3.Connection, document_uuid: str) -> bool:
    for table in ("covered", "touches", "landings"):
        if conn.execute(f"SELECT 1 FROM {table} WHERE document_uuid = ? LIMIT 1", (document_uuid,)).fetchone():
            return True
    return False


def all_changes(conn: sqlite3.Connection) -> list[tuple[str, int, str]]:
    return [(str(c), int(s), str(p)) for c, s, p in conn.execute("SELECT change_uuid, seq, path FROM changes ORDER BY seq, change_uuid")]


def covered_by_change(conn: sqlite3.Connection, change_uuid: str) -> list[CoveredRow]:
    query = "SELECT change_uuid, document_uuid, effect, seq FROM covered WHERE change_uuid = ? ORDER BY document_uuid"
    return [CoveredRow(str(c), str(r), str(e), int(s)) for c, r, e, s in conn.execute(query, (change_uuid,))]


def all_touches(conn: sqlite3.Connection) -> list[TouchRow]:
    query = "SELECT commit_id, change_uuid, document_uuid, path FROM touches ORDER BY rowid"
    return [TouchRow(str(c), None if u is None else str(u), str(r), str(p)) for c, u, r, p in conn.execute(query)]


def document_touches(conn: sqlite3.Connection, document_uuid: str) -> list[TouchRow]:
    """Each commit that touched the document, with the Change it names and the path, oldest first."""
    query = "SELECT commit_id, change_uuid, document_uuid, path FROM touches WHERE document_uuid = ? ORDER BY rowid"
    return [TouchRow(str(c), None if u is None else str(u), str(r), str(p)) for c, u, r, p in conn.execute(query, (document_uuid,))]


def document_touches_many(conn: sqlite3.Connection, document_uuids: Iterable[str]) -> list[TouchRow]:
    """Each commit that touched any of the documents, with the Change it names and the path, oldest first: one query."""
    query = f"SELECT commit_id, change_uuid, document_uuid, path FROM touches WHERE document_uuid {IN_SET} ORDER BY rowid"
    rows = conn.execute(query, (_json_set(document_uuids),))
    return [TouchRow(str(c), None if u is None else str(u), str(r), str(p)) for c, u, r, p in rows]


def all_change_edits(conn: sqlite3.Connection) -> list[tuple[str, int, str]]:
    return [(str(c), int(s), str(p)) for c, s, p in conn.execute("SELECT change_uuid, seq, path FROM change_edits ORDER BY seq")]


def document_paths(conn: sqlite3.Connection, document_uuids: Iterable[str]) -> dict[str, set[str]]:
    """Each path a commit touched each document at: one query."""
    query = f"SELECT document_uuid, path FROM touches WHERE document_uuid {IN_SET}"
    found: dict[str, set[str]] = {}
    for document_uuid, path in conn.execute(query, (_json_set(document_uuids),)):
        found.setdefault(str(document_uuid), set()).add(str(path))
    return found
