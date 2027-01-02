"""SQLite effects: open, write and read one repository's index. No decisions about what to index or answer.

Links are resolved when read, through indexed joins on the cited ID, UUID or path, so a refresh never rewrites another
file's rows. Full-text tables hold no text (`contentless_delete=1`), so a changed file's rows are deleted by row ID.
"""

import json
import math
import sqlite3
import time
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.context_retrieval.extraction import ExtractedFile

SCHEMA_VERSION = "10"
BUSY_TIMEOUT_MILLISECONDS = 30_000
# Column weights for BM25: document ID, title, heading, body, front matter.
SEARCH_WEIGHTS = (10.0, 5.0, 3.0, 1.0, 0.5)
# FTS5's own BM25 constants (https://www.sqlite.org/fts5.html#the_bm25_function, read 2026-12-08), which ranking across
# several indexes reproduces with statistics summed over all of them.
BM25_K1 = 1.2
BM25_B = 0.75
BM25_SMALLEST_IDF = 1e-6
WEIGHT_STEP = 0.5  # every weight is a multiple of it, so a row's weighted count of a phrase is too
MAXIMUM_SOURCES = 15  # attached indexes beside the repository's own
MINIMUM_SQLITE = (3, 43, 0)  # contentless_delete (https://www.sqlite.org/fts5.html#contentless_delete_tables, read 2026-12-06)

TABLES = (
    "CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    """CREATE TABLE files (
        file_id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, blob TEXT, mtime_ns INTEGER NOT NULL, size INTEGER NOT NULL,
        skipped_because TEXT)""",
    """CREATE TABLE documents (
        file_id INTEGER PRIMARY KEY, record_id TEXT, document_uuid TEXT, kind TEXT, title TEXT NOT NULL, status TEXT,
        sealed INTEGER NOT NULL, ratified INTEGER NOT NULL, consideration TEXT, characters INTEGER NOT NULL)""",
    "CREATE INDEX documents_by_record_id ON documents (record_id)",
    "CREATE INDEX documents_by_document_uuid ON documents (document_uuid)",
    "CREATE INDEX documents_by_kind ON documents (kind)",
    "CREATE INDEX documents_by_consideration ON documents (consideration)",
    """CREATE TABLE sections (
        file_id INTEGER NOT NULL, ordinal INTEGER NOT NULL, heading TEXT NOT NULL, level INTEGER NOT NULL,
        start_line INTEGER NOT NULL, end_line INTEGER NOT NULL, PRIMARY KEY (file_id, ordinal)) WITHOUT ROWID""",
    """CREATE TABLE links (
        file_id INTEGER NOT NULL, section TEXT NOT NULL, relation TEXT NOT NULL, raw TEXT NOT NULL,
        cited_id TEXT, cited_uuid TEXT, cited_path TEXT, target_section TEXT, version TEXT, effect TEXT)""",
    "CREATE INDEX links_by_file ON links (file_id)",
    "CREATE INDEX links_by_cited_id ON links (cited_id)",
    "CREATE INDEX links_by_cited_uuid ON links (cited_uuid)",
    "CREATE INDEX links_by_cited_path ON links (cited_path)",
    "CREATE TABLE tokens (token_id INTEGER PRIMARY KEY, token TEXT NOT NULL UNIQUE)",
    "CREATE VIRTUAL TABLE token_trigrams USING fts5(token, content='', tokenize='trigram case_sensitive 1')",
    "CREATE TABLE file_tokens (token_id INTEGER NOT NULL, file_id INTEGER NOT NULL, PRIMARY KEY (token_id, file_id)) WITHOUT ROWID",
    "CREATE INDEX file_tokens_by_file ON file_tokens (file_id)",
    "CREATE VIRTUAL TABLE search USING fts5(record_id, title, heading, body, front_matter, content='', contentless_delete=1)",
    "CREATE TABLE search_rows (row_id INTEGER PRIMARY KEY, file_id INTEGER NOT NULL, heading TEXT NOT NULL)",
    "CREATE INDEX search_rows_by_file ON search_rows (file_id)",
    "CREATE TABLE former_ids (former_id TEXT NOT NULL, path TEXT NOT NULL, PRIMARY KEY (former_id, path)) WITHOUT ROWID",
    "CREATE INDEX former_ids_by_path ON former_ids (path)",
    # History, read from git: each commit HEAD reaches, the Changes its trailers name, the paths it changed and renames.
    # `history_order` rises with history: a commit comes after its parents, so commits made in one second keep their order.
    """CREATE TABLE commits (
        commit_id TEXT PRIMARY KEY, committed_at INTEGER NOT NULL, history_order INTEGER NOT NULL, summary TEXT NOT NULL) WITHOUT ROWID""",
    """CREATE TABLE commit_changes (
        commit_id TEXT NOT NULL, change_uuid TEXT NOT NULL, named_by TEXT NOT NULL, PRIMARY KEY (commit_id, change_uuid)) WITHOUT ROWID""",
    "CREATE INDEX commit_changes_by_change ON commit_changes (change_uuid)",
    "CREATE TABLE commit_paths (commit_id TEXT NOT NULL, path TEXT NOT NULL, PRIMARY KEY (commit_id, path)) WITHOUT ROWID",
    # The paths a commit holds under each Assumption: every path it changed, for each Assumption its
    # `Relies-On-Assumption-UUID` trailers name, and, where squash merging is on, the paths a Change record it holds
    # stores for an Assumption in `assumption_paths` that it changed.
    """CREATE TABLE commit_assumptions (
        commit_id TEXT NOT NULL, assumption_uuid TEXT NOT NULL, path TEXT NOT NULL,
        PRIMARY KEY (commit_id, assumption_uuid, path)) WITHOUT ROWID""",
    "CREATE INDEX commit_assumptions_by_assumption ON commit_assumptions (assumption_uuid)",
    # A file a later commit releases from an Assumption by a `Releases-Assumption-Path` trailer: it does not rest on it.
    """CREATE TABLE commit_assumption_releases (
        commit_id TEXT NOT NULL, assumption_uuid TEXT NOT NULL, path TEXT NOT NULL,
        PRIMARY KEY (commit_id, assumption_uuid, path)) WITHOUT ROWID""",
    "CREATE INDEX commit_paths_by_path ON commit_paths (path)",
    # Where squash merging is on, a commit naming several Changes gives each path only to the Changes whose stored
    # `changed_paths` list it; a commit with no row here gives every path to every Change it names.
    """CREATE TABLE commit_path_changes (
        commit_id TEXT NOT NULL, path TEXT NOT NULL, change_uuid TEXT NOT NULL,
        PRIMARY KEY (commit_id, path, change_uuid)) WITHOUT ROWID""",
    # The sections of a Markdown file each commit altered (section_alterations): `trail` is a JSON list of headings below
    # the title, `[]` the opening, NULL the file whole (added or removed) or its header (effect `header`).
    """CREATE TABLE commit_sections (
        commit_id TEXT NOT NULL, path TEXT NOT NULL, ordinal INTEGER NOT NULL, trail TEXT, effect TEXT NOT NULL,
        former_trail TEXT, PRIMARY KEY (commit_id, path, ordinal)) WITHOUT ROWID""",
    """CREATE TABLE path_renames (
        old_path TEXT NOT NULL, new_path TEXT NOT NULL, renamed_at INTEGER NOT NULL,
        PRIMARY KEY (new_path, old_path, renamed_at)) WITHOUT ROWID""",
)


@dataclass(frozen=True)
class StoredFile:
    file_id: int
    blob: str | None
    mtime_ns: int
    size: int


@dataclass(frozen=True)
class Document:
    file_id: int
    path: str
    document_id: str | None
    document_uuid: str | None
    kind: str | None
    title: str
    status: str | None
    sealed: bool
    ratified: bool
    consideration: str | None
    characters: int


@dataclass(frozen=True)
class Edge:
    source: int
    target: int | None
    relation: str
    raw: str
    section: str
    target_section: str | None
    cited_id: str | None
    version: str | None = None  # the version a reference object names
    effect: str | None = None  # what a Change did to the document a `covers_documents` entry names


@dataclass(frozen=True)
class SectionSpan:
    heading: str
    level: int
    start_line: int
    end_line: int


class SQLiteTooOld(RuntimeError):
    """The SQLite library lacks a feature the index needs."""


def check_sqlite_version(version: tuple[int, ...] = sqlite3.sqlite_version_info) -> None:
    if version < MINIMUM_SQLITE:
        needed = ".".join(map(str, MINIMUM_SQLITE))
        raise SQLiteTooOld(f"SQLite {'.'.join(map(str, version))} is too old: the index needs {needed} or later")


_WAL_RETRY_SECONDS = 0.02


def open_database(path: Path) -> sqlite3.Connection:
    """Autocommit; WAL so readers never block the writer; callers open write transactions with BEGIN IMMEDIATE."""
    conn = sqlite3.connect(path, timeout=BUSY_TIMEOUT_MILLISECONDS / 1000, isolation_level=None)
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MILLISECONDS}")
    try:
        use_wal(conn)
    except BaseException:
        conn.close()
        raise
    return conn


def use_wal(conn: sqlite3.Connection) -> None:
    """Switch to WAL, waiting while another connection holds the lock the switch needs.

    SQLite answers a journal-mode change it cannot lock at once with "database is locked" without calling its busy
    handler, so sessions opening a new index together would fail; the wait is retried here, up to the busy timeout.
    """
    deadline = time.monotonic() + BUSY_TIMEOUT_MILLISECONDS / 1000
    while True:
        try:
            if conn.execute("PRAGMA journal_mode = WAL").fetchone()[0] == "wal":
                return
        except sqlite3.OperationalError as error:
            if "locked" not in str(error) and "busy" not in str(error):
                raise
            if time.monotonic() >= deadline:
                raise
        else:
            if time.monotonic() >= deadline:
                raise sqlite3.OperationalError("database is locked: the index could not switch to WAL")
        time.sleep(_WAL_RETRY_SECONDS)


def has_tables(conn: sqlite3.Connection) -> bool:
    return bool(conn.execute("SELECT count(*) FROM sqlite_master WHERE name = 'meta'").fetchone()[0])


def create_tables(conn: sqlite3.Connection) -> None:
    for statement in TABLES:
        conn.execute(statement)
    set_meta(conn, "schema_version", SCHEMA_VERSION)


def meta(conn: sqlite3.Connection, key: str) -> str | None:
    try:
        row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    except sqlite3.DatabaseError:
        return None
    return str(row[0]) if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute("INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value", (key, value))


def stored_files(conn: sqlite3.Connection) -> dict[str, StoredFile]:
    return {
        str(p): StoredFile(int(i), b, int(m), int(s))
        for i, p, b, m, s in conn.execute("SELECT file_id, path, blob, mtime_ns, size FROM files")
    }


def delete_file(conn: sqlite3.Connection, file_id: int) -> None:
    """Every row a file gave, each found through an index on its file."""
    row_ids = [(row_id,) for (row_id,) in conn.execute("SELECT row_id FROM search_rows WHERE file_id = ?", (file_id,))]
    conn.executemany("DELETE FROM search WHERE rowid = ?", row_ids)
    for table in ("search_rows", "documents", "sections", "links", "file_tokens", "files"):
        conn.execute(f"DELETE FROM {table} WHERE file_id = ?", (file_id,))


def insert_file(conn: sqlite3.Connection, path: str, blob: str | None, stamp: tuple[int, int], skipped_because: str | None) -> int:
    cursor = conn.execute(
        "INSERT INTO files (path, blob, mtime_ns, size, skipped_because) VALUES (?, ?, ?, ?, ?)",
        (path, blob, stamp[0], stamp[1], skipped_because),
    )
    return int(cursor.lastrowid or 0)


def _token_ids(conn: sqlite3.Connection, tokens: Iterable[str]) -> list[int]:
    ids = []
    for token in tokens:
        row = conn.execute("SELECT token_id FROM tokens WHERE token = ?", (token,)).fetchone()
        if row is None:
            token_id = int(conn.execute("INSERT INTO tokens (token) VALUES (?)", (token,)).lastrowid or 0)
            conn.execute("INSERT INTO token_trigrams (rowid, token) VALUES (?, ?)", (token_id, token))
            ids.append(token_id)
        else:
            ids.append(int(row[0]))
    return ids


def insert_extracted(conn: sqlite3.Connection, file_id: int, extracted: ExtractedFile, consideration: str | None, characters: int) -> None:
    d = extracted.document
    conn.execute(
        "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (file_id, d.document_id, d.document_uuid, d.kind, d.title, d.status, int(d.sealed), int(d.ratified), consideration, characters),
    )
    conn.executemany(
        "INSERT INTO sections VALUES (?, ?, ?, ?, ?, ?)",
        [(file_id, s.ordinal, s.heading, s.level, s.start_line, s.end_line) for s in extracted.sections],
    )
    conn.executemany(
        "INSERT INTO links VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (file_id, k.section, k.relation, k.raw, k.cited_id, k.cited_uuid, k.cited_path, k.target_section, k.version, k.effect)
            for k in extracted.links
        ],
    )
    conn.executemany(
        "INSERT INTO file_tokens VALUES (?, ?)", [(token_id, file_id) for token_id in _token_ids(conn, sorted(extracted.tokens))]
    )
    for row in extracted.search_rows:
        row_id = int(conn.execute("INSERT INTO search_rows (file_id, heading) VALUES (?, ?)", (file_id, row.heading)).lastrowid or 0)
        conn.execute(
            "INSERT INTO search (rowid, record_id, title, heading, body, front_matter) VALUES (?, ?, ?, ?, ?, ?)",
            (row_id, row.document_id, row.title, row.heading, row.body, row.front_matter),
        )


def replace_former_id(conn: sqlite3.Connection, former_id: str, old_path: str, new_path: str) -> None:
    """A rename: the old ID now names the new path, and so does every ID that named the old path."""
    conn.execute("UPDATE former_ids SET path = ? WHERE path = ?", (new_path, old_path))
    conn.execute("INSERT OR IGNORE INTO former_ids (former_id, path) VALUES (?, ?)", (former_id, new_path))


# ---------- reads ----------

_DOCUMENT_COLUMNS = (
    "d.file_id, f.path, d.record_id, d.document_uuid, d.kind, d.title, d.status, d.sealed, d.ratified, d.consideration, d.characters"
)


def _document(row: Sequence[object]) -> Document:
    file_id, path, document_id, document_uuid, kind, title, status, sealed, ratified, consideration, characters = row
    return Document(
        int(str(file_id)),
        str(path),
        None if document_id is None else str(document_id),
        None if document_uuid is None else str(document_uuid),
        None if kind is None else str(kind),
        str(title),
        None if status is None else str(status),
        bool(sealed),
        bool(ratified),
        None if consideration is None else str(consideration),
        int(str(characters)),
    )


def documents_where(conn: sqlite3.Connection, condition: str, parameters: Sequence[object] = ()) -> list[Document]:
    query = f"SELECT {_DOCUMENT_COLUMNS} FROM documents d JOIN files f ON f.file_id = d.file_id WHERE {condition} ORDER BY f.path"
    return [_document(row) for row in conn.execute(query, parameters)]


# A set of values travels as one JSON array parameter, read by `json_each`, so a query over a thousand subjects is still
# one query (https://www.sqlite.org/json1.html#jeach, read 2026-12-22).
IN_SET = "IN (SELECT value FROM json_each(?))"


def json_set(values: Iterable[object]) -> str:
    return json.dumps(sorted(set(values), key=str))


def documents_by_ids(conn: sqlite3.Connection, file_ids: Iterable[int]) -> dict[int, Document]:
    return {document.file_id: document for document in documents_where(conn, f"d.file_id {IN_SET}", (json_set(file_ids),))}


def documents_by_paths(conn: sqlite3.Connection, paths: Iterable[str]) -> dict[str, Document]:
    return {document.path: document for document in documents_where(conn, f"f.path {IN_SET}", (json_set(paths),))}


def documents_of_kind(conn: sqlite3.Connection, kind: str) -> list[Document]:
    return documents_where(conn, "d.kind = ?", (kind,))


def documents_by_document_ids(conn: sqlite3.Connection, document_ids: Iterable[str]) -> dict[str, list[Document]]:
    found: dict[str, list[Document]] = {}
    for document in documents_where(conn, f"d.record_id {IN_SET}", (json_set(document_ids),)):
        found.setdefault(str(document.document_id), []).append(document)
    return found


def documents_by_uuids(conn: sqlite3.Connection, document_uuids: Iterable[str]) -> dict[str, list[Document]]:
    found: dict[str, list[Document]] = {}
    for document in documents_where(conn, f"d.document_uuid {IN_SET}", (json_set(document_uuids),)):
        found.setdefault(str(document.document_uuid), []).append(document)
    return found


def documents_by_path_endings(conn: sqlite3.Connection, endings: Iterable[str]) -> dict[str, list[Document]]:
    """For each ending, the documents whose path ends `/{ending}`, in one query."""
    wanted = sorted(set(endings))
    if not wanted:
        return {}
    escaped = json.dumps(["%/" + ending.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") for ending in wanted])
    query = (
        f"SELECT j.key, {_DOCUMENT_COLUMNS} FROM json_each(?) j JOIN files f ON f.path LIKE j.value ESCAPE '\\' "
        "JOIN documents d ON d.file_id = f.file_id ORDER BY f.path"
    )
    found: dict[str, list[Document]] = {}
    for row in conn.execute(query, (escaped,)):
        found.setdefault(wanted[int(row[0])], []).append(_document(row[1:]))
    return found


def sections_of_many(conn: sqlite3.Connection, file_ids: Iterable[int]) -> dict[int, list[SectionSpan]]:
    query = f"SELECT file_id, heading, level, start_line, end_line FROM sections WHERE file_id {IN_SET} ORDER BY file_id, ordinal"
    found: dict[int, list[SectionSpan]] = {}
    for file_id, heading, level, start, end in conn.execute(query, (json_set(file_ids),)):
        found.setdefault(int(file_id), []).append(SectionSpan(str(heading), int(level), int(start), int(end)))
    return found


def former_ids_of_paths(conn: sqlite3.Connection, paths: Iterable[str]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    query = f"SELECT path, former_id FROM former_ids WHERE path {IN_SET} ORDER BY former_id"
    for path, former in conn.execute(query, (json_set(paths),)):
        found.setdefault(str(path), []).append(str(former))
    return found


def paths_of_former_ids(conn: sqlite3.Connection, former_ids: Iterable[str]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for former, path in conn.execute(f"SELECT former_id, path FROM former_ids WHERE former_id {IN_SET}", (json_set(former_ids),)):
        found.setdefault(str(former), []).append(str(path))
    return found


def former_ids_of(conn: sqlite3.Connection, path: str) -> list[str]:
    return [str(former) for (former,) in conn.execute("SELECT former_id FROM former_ids WHERE path = ? ORDER BY former_id", (path,))]


def paths_of_former_id(conn: sqlite3.Connection, former_id: str) -> list[str]:
    return [str(path) for (path,) in conn.execute("SELECT path FROM former_ids WHERE former_id = ?", (former_id,))]


_RESOLVED_EDGES = """
    SELECT l.file_id, coalesce(di.file_id, du.file_id, fp.file_id, ff.file_id), l.relation, l.raw, l.section, l.target_section, l.cited_id,
        l.version, l.effect
    FROM links l
    LEFT JOIN documents di ON di.record_id = l.cited_id
    LEFT JOIN documents du ON du.document_uuid = l.cited_uuid
    LEFT JOIN files fp ON fp.path = l.cited_path AND fp.skipped_because IS NULL
    LEFT JOIN former_ids fo ON fo.former_id = l.cited_id AND di.file_id IS NULL
    LEFT JOIN files ff ON ff.path = fo.path
"""


def _edges(conn: sqlite3.Connection, condition: str, parameters: Sequence[object]) -> list[Edge]:
    rows = conn.execute(f"{_RESOLVED_EDGES} WHERE {condition}", parameters)
    return [
        Edge(int(s), None if t is None else int(t), str(r), str(w), str(n), None if g is None else str(g), c, v, e)
        for s, t, r, w, n, g, c, v, e in rows
    ]


def outbound(conn: sqlite3.Connection, file_id: int) -> list[Edge]:
    return _edges(conn, "l.file_id = ?", (file_id,))


def inbound(conn: sqlite3.Connection, document: Document) -> list[Edge]:
    """Every link that names the document: by its ID, a former ID, its UUID or its path."""
    keys = [document.document_id, *former_ids_of(conn, document.path)]
    conditions = ["l.cited_path = ?"]
    parameters: list[object] = [document.path]
    for key in filter(None, keys):
        conditions.append("l.cited_id = ?")
        parameters.append(key)
    if document.document_uuid:
        conditions.append("l.cited_uuid = ?")
        parameters.append(document.document_uuid)
    edges = _edges(conn, " OR ".join(conditions), parameters)
    return [edge for edge in edges if edge.target == document.file_id and edge.source != document.file_id]


def files_with_relation(conn: sqlite3.Connection, relation: str) -> frozenset[int]:
    """The files that hold at least one link under the relation, such as the Change an `overturned` mark names."""
    return frozenset(int(row[0]) for row in conn.execute("SELECT DISTINCT file_id FROM links WHERE relation = ?", (relation,)))


def outbound_many(conn: sqlite3.Connection, file_ids: Iterable[int]) -> list[Edge]:
    return _edges(conn, f"l.file_id {IN_SET}", (json_set(file_ids),))


def inbound_many(conn: sqlite3.Connection, documents: Iterable[Document]) -> list[Edge]:
    """Every link naming any of the documents, by ID, former ID, UUID or path, in two queries however many there are;
    a document's links to itself are left out."""
    wanted = {document.file_id: document for document in documents}
    if not wanted:
        return []
    paths = [document.path for document in wanted.values()]
    former = former_ids_of_paths(conn, paths)
    ids = [document.document_id for document in wanted.values() if document.document_id] + [i for found in former.values() for i in found]
    uuids = [document.document_uuid for document in wanted.values() if document.document_uuid]
    edges = _edges(
        conn, f"l.cited_path {IN_SET} OR l.cited_id {IN_SET} OR l.cited_uuid {IN_SET}", (json_set(paths), json_set(ids), json_set(uuids))
    )
    return [edge for edge in edges if edge.target in wanted and edge.source != edge.target]


def unresolved_from(conn: sqlite3.Connection, file_id: int) -> list[Edge]:
    """The file's document citations (by ID) that name no document here."""
    return [edge for edge in outbound(conn, file_id) if edge.target is None and edge.cited_id is not None]


def links_naming(conn: sqlite3.Connection, cited_id: str) -> list[Edge]:
    return _edges(conn, "l.cited_id = ?", (cited_id,))


def links_naming_many(conn: sqlite3.Connection, cited_ids: Iterable[str]) -> list[Edge]:
    return _edges(conn, f"l.cited_id {IN_SET}", (json_set(cited_ids),))


def unresolved_count(conn: sqlite3.Connection) -> int:
    query = (
        "SELECT count(*) FROM links l LEFT JOIN documents di ON di.record_id = l.cited_id "
        "LEFT JOIN former_ids fo ON fo.former_id = l.cited_id WHERE l.cited_id IS NOT NULL AND di.file_id IS NULL AND fo.path IS NULL"
    )
    return int(conn.execute(query).fetchone()[0])


def literal_files(conn: sqlite3.Connection, needle: str) -> set[int]:
    """Files holding the needle as a substring of one of their literal tokens, in every index answered over."""
    phrase = '"' + needle.replace('"', '""') + '"'
    found: set[int] = set()
    for schema, number in index_sources(conn):
        query = (
            f"SELECT DISTINCT ft.file_id FROM {schema}.token_trigrams JOIN {schema}.file_tokens ft "
            "ON ft.token_id = token_trigrams.rowid WHERE token_trigrams MATCH ?"
        )
        found |= {global_file_id(number, int(file_id)) for (file_id,) in conn.execute(query, (phrase,))}
    return found


def literal_files_many(conn: sqlite3.Connection, needles: Iterable[str]) -> dict[str, set[int]]:
    """For each needle, the files holding it inside one of their literal tokens: one query per index answered over,
    however many needles. Each token the trigram index offers is checked for each needle, as `grep -F` would."""
    wanted = sorted(set(needles))
    found: dict[str, set[int]] = {needle: set() for needle in wanted}
    if not wanted:
        return found
    expression = " OR ".join('"' + needle.replace('"', '""') + '"' for needle in wanted)
    for schema, number in index_sources(conn):
        query = (
            f"SELECT t.token, ft.file_id FROM {schema}.token_trigrams JOIN {schema}.tokens t ON t.token_id = token_trigrams.rowid "
            f"JOIN {schema}.file_tokens ft ON ft.token_id = t.token_id WHERE token_trigrams MATCH ?"
        )
        for token, file_id in conn.execute(query, (expression,)):
            for needle in wanted:
                if needle in token:
                    found[needle].add(global_file_id(number, int(file_id)))
    return found


MAXIMUM_COMPOUND_SELECT = 500  # SQLite's default SQLITE_MAX_COMPOUND_SELECT (https://www.sqlite.org/limits.html, read 2026-12-22)


def phrase_files_many(conn: sqlite3.Connection, phrases: Iterable[str]) -> dict[str, set[int]]:
    """For each phrase, the files holding it in any section: one compound query per index answered over, per 500
    phrases (SQLite's limit on the parts of one compound query)."""
    wanted = sorted(set(phrases))
    found: dict[str, set[int]] = {phrase: set() for phrase in wanted}
    for schema, number in index_sources(conn):
        for start in range(0, len(wanted), MAXIMUM_COMPOUND_SELECT):
            chunk = wanted[start : start + MAXIMUM_COMPOUND_SELECT]
            parts = [
                f"SELECT {position} AS phrase, sr.file_id FROM {schema}.search JOIN {schema}.search_rows sr "
                "ON sr.row_id = search.rowid WHERE search MATCH ?"
                for position in range(len(chunk))
            ]
            for position, file_id in conn.execute(" UNION ALL ".join(parts), [match_expression([phrase]) for phrase in chunk]):
                found[chunk[int(position)]].add(global_file_id(number, int(file_id)))
    return found


@dataclass(frozen=True)
class SearchHit:
    file_id: int
    heading: str
    score: float


def match_expression(phrases: Iterable[str]) -> str:
    """An FTS5 query matching any of the phrases, each quoted so nothing in it is read as query syntax."""
    return " OR ".join('"' + phrase.replace('"', '""') + '"' for phrase in dict.fromkeys(phrases))


def _best_per_file(rows: Iterable[tuple[int, str, float]]) -> list[SearchHit]:
    best: dict[int, SearchHit] = {}
    for file_id, heading, score in sorted(rows, key=lambda row: (row[2], row[0])):
        best.setdefault(file_id, SearchHit(file_id, heading, score))
    return sorted(best.values(), key=lambda hit: (hit.score, hit.file_id))


def search(conn: sqlite3.Connection, phrases: Sequence[str]) -> list[SearchHit]:
    """Every file holding any of the phrases once, at its best section's BM25 score, best first.

    Over several indexes the score is the one a single index holding all of their rows would give: each row's weighted
    count of each phrase is recovered from its one-phrase score, then scored again with statistics summed over every
    index. Merging each index's own scores would rank a file by which index holds it."""
    if not phrases:
        return []
    sources = index_sources(conn)
    if len(sources) == 1:
        weights = ", ".join(map(str, SEARCH_WEIGHTS))
        query = (
            f"SELECT sr.file_id, sr.heading, bm25(search, {weights}) AS score FROM main.search "
            "JOIN main.search_rows sr ON sr.row_id = search.rowid WHERE search MATCH ?"
        )
        return _best_per_file((int(f), str(h), float(s)) for f, h, s in conn.execute(query, (match_expression(phrases),)))
    return _best_per_file(_search_across(conn, sources, list(dict.fromkeys(phrases))))


# ---------- several indexes ----------
#
# The repository's own index is `main`. Another index answered over with it (an engine's pinned kernel, say) is attached
# under its own schema; temporary views named like the tables shadow them, so every read above sees one set of files.
# An attached index's file IDs are negative and its paths are read from the repository's root, so neither meets the
# repository's own. Where both declare a document ID, the ID names the repository's own document.

SOURCES_TABLE = "index_sources"
_SHADOWED_VIEWS = {
    "files": "{file_id}, {prefix}path, blob, mtime_ns, size, skipped_because",
    "documents": "{file_id}, {record_id}, document_uuid, kind, title, status, sealed, ratified, {prefix}consideration, characters",
    "sections": "{file_id}, ordinal, heading, level, start_line, end_line",
    "links": "{file_id}, section, relation, raw, cited_id, cited_uuid, {prefix}cited_path, target_section, version, effect",
    "former_ids": "former_id, {prefix}path",
}


@dataclass(frozen=True)
class AttachedIndex:
    schema: str  # the name it is attached under: lowercase letters and underscores
    database: Path
    prefix: str  # where its files sit, read from the repository's root


def global_file_id(number: int, file_id: int) -> int:
    """A file's ID across every index answered over: the repository's own unchanged, an attached index's negative."""
    return file_id if number == 0 else -(file_id * (MAXIMUM_SOURCES + 1) + number)


def index_sources(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    """(schema, number) for every index answered over, the repository's own first."""
    attached = conn.execute("SELECT count(*) FROM sqlite_temp_master WHERE name = ?", (SOURCES_TABLE,)).fetchone()[0]
    if not attached:
        return [("main", 0)]
    return [(str(s), int(n)) for s, n in conn.execute(f"SELECT schema, number FROM temp.{SOURCES_TABLE} ORDER BY number")]


def _sql_text(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def attach_indexes(conn: sqlite3.Connection, indexes: Sequence[AttachedIndex]) -> None:
    """Answer over the repository's index and each of these as one. Call before the connection is made read-only."""
    if not indexes:
        return
    if len(indexes) > MAXIMUM_SOURCES:
        raise ValueError(f"at most {MAXIMUM_SOURCES} indexes may be attached beside the repository's own")
    conn.execute(f"CREATE TEMP TABLE {SOURCES_TABLE} (schema TEXT NOT NULL, number INTEGER NOT NULL)")
    conn.execute(f"INSERT INTO temp.{SOURCES_TABLE} VALUES ('main', 0)")
    earlier = ["main"]
    selects: dict[str, list[str]] = {name: [f"SELECT * FROM main.{name}"] for name in _SHADOWED_VIEWS}
    for number, index in enumerate(indexes, start=1):
        if not index.schema.replace("_", "").isalpha() or not index.schema.islower():
            raise ValueError(f"an attached index's schema is lowercase letters and underscores, not `{index.schema}`")
        conn.execute(f"ATTACH DATABASE ? AS {index.schema}", (str(index.database),))
        conn.execute(f"INSERT INTO temp.{SOURCES_TABLE} VALUES (?, ?)", (index.schema, number))
        taken = " UNION ".join(f"SELECT record_id FROM {schema}.documents WHERE record_id IS NOT NULL" for schema in earlier)
        prefix = _sql_text(index.prefix.rstrip("/") + "/")
        columns = {
            "file_id": f"-(file_id * {MAXIMUM_SOURCES + 1} + {number})",
            "prefix": f"{prefix} || ",
            "record_id": f"CASE WHEN record_id IN ({taken}) THEN NULL ELSE record_id END",
        }
        for name, shape in _SHADOWED_VIEWS.items():
            selects[name].append(f"SELECT {shape.format(**columns)} FROM {index.schema}.{name}")
        earlier.append(index.schema)
    for name, parts in selects.items():
        conn.execute(f"CREATE TEMP VIEW {name} AS " + " UNION ALL ".join(parts))


def _varints(blob: bytes) -> list[int]:
    """SQLite's variable-length integers, as FTS5 writes them in its shadow tables."""
    values, position = [], 0
    while position < len(blob):
        value = 0
        for byte_number in range(9):
            byte = blob[position]
            position += 1
            if byte_number == 8:
                value = (value << 8) | byte
                break
            value = (value << 7) | (byte & 0x7F)
            if not byte & 0x80:
                break
        values.append(value)
    return values


def _row_and_token_totals(conn: sqlite3.Connection, schema: str) -> tuple[int, int]:
    """(rows, tokens) in an index's search table, from the totals FTS5 keeps (its data row 1)."""
    row = conn.execute(f"SELECT block FROM {schema}.search_data WHERE id = 1").fetchone()
    totals = _varints(bytes(row[0])) if row and row[0] else []
    return (totals[0], sum(totals[1:])) if totals else (0, 0)


def _row_lengths(conn: sqlite3.Connection, schema: str, row_ids: Sequence[int]) -> dict[int, int]:
    lengths: dict[int, int] = {}
    for start in range(0, len(row_ids), 500):
        chunk = row_ids[start : start + 500]
        query = f"SELECT id, sz FROM {schema}.search_docsize WHERE id IN ({','.join('?' * len(chunk))})"
        lengths.update((int(i), sum(_varints(bytes(size)))) for i, size in conn.execute(query, chunk))
    return lengths


def _idf(rows: int, hits: int) -> float:
    return max(math.log((rows - hits + 0.5) / (hits + 0.5)), BM25_SMALLEST_IDF)


def _length_norm(length: int, average: float) -> float:
    return BM25_K1 * (1 - BM25_B + BM25_B * length / average) if average else BM25_K1


def _search_across(conn: sqlite3.Connection, sources: list[tuple[str, int]], phrases: list[str]) -> list[tuple[int, str, float]]:
    weights = ", ".join(map(str, SEARCH_WEIGHTS))
    totals = {schema: _row_and_token_totals(conn, schema) for schema, _ in sources}
    all_rows = sum(rows for rows, _ in totals.values())
    all_tokens = sum(tokens for _, tokens in totals.values())
    average = all_tokens / all_rows if all_rows else 0.0
    rows: dict[tuple[str, int], tuple[int, str]] = {}
    scores: dict[tuple[str, int], float] = {}
    for phrase in phrases:
        counts: list[tuple[tuple[str, int], float, int]] = []
        for schema, number in sources:
            query = (
                f"SELECT search.rowid, sr.file_id, sr.heading, bm25(search, {weights}) FROM {schema}.search "
                f"JOIN {schema}.search_rows sr ON sr.row_id = search.rowid WHERE search MATCH ?"
            )
            matched = conn.execute(query, (match_expression([phrase]),)).fetchall()
            if not matched:
                continue
            local_rows, local_tokens = totals[schema]
            local_average = local_tokens / local_rows if local_rows else 0.0
            local_idf = _idf(local_rows, len(matched))
            lengths = _row_lengths(conn, schema, [int(r[0]) for r in matched])
            for row_id, file_id, heading, score in matched:
                key = (schema, int(row_id))
                rows[key] = (global_file_id(number, int(file_id)), str(heading))
                length = lengths.get(int(row_id), 0)
                share = -float(score) / local_idf  # F(k1+1) / (F + norm), solved for F below
                weighted = share * _length_norm(length, local_average) / (BM25_K1 + 1 - share)
                counts.append((key, round(weighted / WEIGHT_STEP) * WEIGHT_STEP, length))
        idf = _idf(all_rows, len(counts))
        for key, weighted, length in counts:
            part = idf * weighted * (BM25_K1 + 1) / (weighted + _length_norm(length, average))
            scores[key] = scores.get(key, 0.0) - part
    return [(rows[key][0], rows[key][1], score) for key, score in scores.items()]


# ---------- history: commits, the Changes their trailers name, the paths they changed ----------


@dataclass(frozen=True)
class CommitRow:
    commit_id: str
    committed_at: int  # seconds since the epoch
    summary: str
    change_uuids: tuple[tuple[str, str], ...]  # (Change UUID, how the commit names it)
    paths: tuple[str, ...]
    path_changes: tuple[tuple[str, str], ...] = ()  # (path, Change UUID) where a squash's paths are split by Change
    assumption_paths: tuple[tuple[str, str], ...] = ()  # (Assumption UUID, path) for each path it holds under an Assumption
    assumption_releases: tuple[tuple[str, str], ...] = ()  # (Assumption UUID, path) for each file it releases from one


@dataclass(frozen=True)
class RenameRow:
    old_path: str
    new_path: str
    renamed_at: int


HISTORY_TABLES = (
    "commits",
    "commit_changes",
    "commit_paths",
    "commit_path_changes",
    "commit_assumptions",
    "commit_assumption_releases",
    "commit_sections",
    "path_renames",
)


@dataclass(frozen=True)
class SectionRow:
    """One section, the header or the whole of a file that a commit altered."""

    commit_id: str
    path: str
    trail: tuple[str, ...] | None  # None: the whole file, or its header
    effect: str
    former_trail: tuple[str, ...] | None = None


def insert_sections(conn: sqlite3.Connection, rows: Sequence[SectionRow]) -> None:
    conn.executemany(
        "INSERT OR IGNORE INTO commit_sections (commit_id, path, ordinal, trail, effect, former_trail) VALUES (?, ?, ?, ?, ?, ?)",
        [
            (
                row.commit_id,
                row.path,
                ordinal,
                None if row.trail is None else json.dumps(list(row.trail)),
                row.effect,
                None if row.former_trail is None else json.dumps(list(row.former_trail)),
            )
            for ordinal, row in enumerate(rows)
        ],
    )


def sections_of_commits(conn: sqlite3.Connection, commit_ids: Iterable[str]) -> list[SectionRow]:
    """The sections each commit altered, in the order they were found: one query."""
    query = f"""SELECT commit_id, path, trail, effect, former_trail FROM main.commit_sections WHERE commit_id {IN_SET}
        ORDER BY commit_id, path, ordinal"""
    return [
        SectionRow(str(c), str(p), None if t is None else tuple(json.loads(t)), str(e), None if f is None else tuple(json.loads(f)))
        for c, p, t, e, f in conn.execute(query, (json_set(commit_ids),))
    ]


def clear_history(conn: sqlite3.Connection) -> None:
    for table in HISTORY_TABLES:
        conn.execute(f"DELETE FROM {table}")


def insert_history(conn: sqlite3.Connection, commits: Sequence[CommitRow], renames: Sequence[RenameRow]) -> None:
    # `commits` comes newest first in history order and is newer than every commit already held, so it numbers on.
    held = int(conn.execute("SELECT coalesce(max(history_order), 0) FROM commits").fetchone()[0])
    conn.executemany(
        "INSERT OR IGNORE INTO commits (commit_id, committed_at, history_order, summary) VALUES (?, ?, ?, ?)",
        [(row.commit_id, row.committed_at, held + len(commits) - position, row.summary) for position, row in enumerate(commits)],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO commit_changes (commit_id, change_uuid, named_by) VALUES (?, ?, ?)",
        [(row.commit_id, change_uuid, named_by) for row in commits for change_uuid, named_by in row.change_uuids],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO commit_paths (commit_id, path) VALUES (?, ?)",
        [(row.commit_id, path) for row in commits for path in row.paths],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO commit_path_changes (commit_id, path, change_uuid) VALUES (?, ?, ?)",
        [(row.commit_id, path, change_uuid) for row in commits for path, change_uuid in row.path_changes],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO commit_assumptions (commit_id, assumption_uuid, path) VALUES (?, ?, ?)",
        [(row.commit_id, assumption_uuid, path) for row in commits for assumption_uuid, path in row.assumption_paths],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO commit_assumption_releases (commit_id, assumption_uuid, path) VALUES (?, ?, ?)",
        [(row.commit_id, assumption_uuid, path) for row in commits for assumption_uuid, path in row.assumption_releases],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO path_renames (old_path, new_path, renamed_at) VALUES (?, ?, ?)",
        [(row.old_path, row.new_path, row.renamed_at) for row in renames],
    )


@dataclass(frozen=True)
class PathCommit:
    """A commit that changed a path one of the subjects names, or named before a rename, with the Change it names."""

    subject: str
    path: str
    commit_id: str
    committed_at: int
    change_uuid: str | None
    history_order: int = 0


def path_commits(conn: sqlite3.Connection, subject_paths: Iterable[tuple[str, str]]) -> list[PathCommit]:
    """Every commit that changed each (subject, path), or a path its file had before a rename up to that rename, with
    the Changes it names (for a squash split by Change, only those whose `changed_paths` list the path; none when no
    Change lists it): one query, however many subjects."""
    pairs = json.dumps(sorted({(subject, path) for subject, path in subject_paths}))
    query = """
        WITH RECURSIVE names(subject, path, until) AS (
            SELECT json_extract(value, '$[0]'), json_extract(value, '$[1]'), 9223372036854775807 FROM json_each(?)
            UNION SELECT names.subject, r.old_path, min(names.until, r.renamed_at) FROM names
            JOIN main.path_renames r ON r.new_path = names.path AND r.renamed_at <= names.until
        )
        SELECT DISTINCT names.subject, names.path, c.commit_id, c.committed_at, cc.change_uuid, c.history_order FROM names
        JOIN main.commit_paths cp ON cp.path = names.path
        JOIN main.commits c ON c.commit_id = cp.commit_id AND c.committed_at <= names.until
        LEFT JOIN main.commit_changes cc ON cc.commit_id = c.commit_id AND (
            NOT EXISTS (SELECT 1 FROM main.commit_path_changes s WHERE s.commit_id = c.commit_id)
            OR EXISTS (SELECT 1 FROM main.commit_path_changes s
                WHERE s.commit_id = c.commit_id AND s.path = names.path AND s.change_uuid = cc.change_uuid))
        ORDER BY c.history_order DESC, cc.change_uuid"""
    return [
        PathCommit(str(s), str(p), str(c), int(t), None if u is None else str(u), int(o))
        for s, p, c, t, u, o in conn.execute(query, (pairs,))
    ]


def paths_matching(conn: sqlite3.Connection, patterns: Iterable[str]) -> dict[str, set[str]]:
    """For each pattern, the paths it names among the files indexed and every path a commit changed: the path itself,
    every path under it as a directory, or every path it matches as a glob (`GLOB`, where `*` crosses `/`)."""
    wanted = sorted(set(patterns))
    query = """
        WITH known(path) AS (SELECT path FROM files UNION SELECT path FROM main.commit_paths)
        SELECT j.key, known.path FROM json_each(?) j JOIN known
        ON known.path = j.value OR substr(known.path, 1, length(rtrim(j.value, '/')) + 1) = rtrim(j.value, '/') || '/'
        OR known.path GLOB j.value"""
    found: dict[str, set[str]] = {pattern: set() for pattern in wanted}
    for position, path in conn.execute(query, (json.dumps(wanted),)):
        found[wanted[int(position)]].add(str(path))
    return found


@dataclass(frozen=True)
class ChangeCommit:
    change_uuid: str
    commit_id: str
    committed_at: int
    summary: str
    named_by: str


def commits_of_changes(conn: sqlite3.Connection, change_uuids: Iterable[str]) -> list[ChangeCommit]:
    """Every commit naming each Change, newest first: one query."""
    query = f"""SELECT cc.change_uuid, c.commit_id, c.committed_at, c.summary, cc.named_by FROM main.commit_changes cc
        JOIN main.commits c ON c.commit_id = cc.commit_id WHERE cc.change_uuid {IN_SET}
        ORDER BY c.history_order DESC"""
    return [ChangeCommit(str(u), str(c), int(t), str(s), str(n)) for u, c, t, s, n in conn.execute(query, (json_set(change_uuids),))]


def paths_of_commits(conn: sqlite3.Connection, commit_ids: Iterable[str]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    query = f"SELECT commit_id, path FROM main.commit_paths WHERE commit_id {IN_SET} ORDER BY path"
    for commit_id, path in conn.execute(query, (json_set(commit_ids),)):
        found.setdefault(str(commit_id), []).append(str(path))
    return found


def assumptions_of_commits(conn: sqlite3.Connection, commit_ids: Iterable[str]) -> dict[str, dict[str, set[str]]]:
    """The paths each commit holds under each Assumption, by commit then Assumption: one query."""
    found: dict[str, dict[str, set[str]]] = {}
    query = f"SELECT commit_id, assumption_uuid, path FROM main.commit_assumptions WHERE commit_id {IN_SET}"
    for commit_id, assumption_uuid, path in conn.execute(query, (json_set(commit_ids),)):
        found.setdefault(str(commit_id), {}).setdefault(str(assumption_uuid), set()).add(str(path))
    return found


PRESENT = "present"
MOVED = "moved"
GONE = "gone"


@dataclass(frozen=True)
class FileStart:
    """A path committed under an Assumption, and the first commit to hold it there, with that commit's time."""

    assumption_uuid: str
    path: str
    commit_id: str
    committed_at: int


def assumption_file_starts(conn: sqlite3.Connection, assumption_uuids: Iterable[str]) -> list[FileStart]:
    """The one reader of which files are committed under each Assumption, each from its first such commit, in Assumption
    then path order: every path of a commit naming it in a trailer and, where squash merging is on, the paths a relying
    Change stores for it (`index.refresh_history`). One query, however many Assumptions."""
    query = f"""SELECT ca.assumption_uuid, ca.path, c.commit_id, min(c.history_order), c.committed_at
        FROM main.commit_assumptions ca JOIN main.commits c ON c.commit_id = ca.commit_id
        WHERE ca.assumption_uuid {IN_SET}
        GROUP BY ca.assumption_uuid, ca.path ORDER BY ca.assumption_uuid, ca.path"""
    rows = conn.execute(query, (json_set(assumption_uuids),))
    return [FileStart(str(a), str(p), str(c), int(t)) for a, p, c, _, t in rows]


@dataclass(frozen=True)
class CommittedFile:
    """A path committed under an Assumption, with the first commit to hold it there and the file now: `present` at that
    path, `moved` to `current_path` by renames since, or `gone`."""

    assumption_uuid: str
    path: str
    commit_id: str
    state: str
    current_path: str


def _latest_releases(conn: sqlite3.Connection, assumption_uuids: str) -> dict[tuple[str, str], int]:
    query = f"""SELECT r.assumption_uuid, r.path, max(c.history_order)
        FROM main.commit_assumption_releases r JOIN main.commits c ON c.commit_id = r.commit_id
        WHERE r.assumption_uuid {IN_SET} GROUP BY r.assumption_uuid, r.path"""
    return {(str(a), str(p)): int(o) for a, p, o in conn.execute(query, (assumption_uuids,))}


def _latest_holds(conn: sqlite3.Connection, assumption_uuids: str) -> dict[tuple[str, str], int]:
    query = f"""SELECT ca.assumption_uuid, ca.path, max(c.history_order)
        FROM main.commit_assumptions ca JOIN main.commits c ON c.commit_id = ca.commit_id
        WHERE ca.assumption_uuid {IN_SET} GROUP BY ca.assumption_uuid, ca.path"""
    return {(str(a), str(p)): int(o) for a, p, o in conn.execute(query, (assumption_uuids,))}


@dataclass(frozen=True)
class AssumptionReleases:
    """When each (Assumption, path) was last released and last held, by history order (larger is newer)."""

    released: Mapping[tuple[str, str], int]
    held: Mapping[tuple[str, str], int]

    def drops(self, assumption_uuid: str, path: str, current_path: str) -> bool:
        """Whether a later commit released the file, by the name it was committed under or the name it has now, and no
        commit after that release named it again."""
        release = max(self.released.get((assumption_uuid, path), -1), self.released.get((assumption_uuid, current_path), -1))
        return release > self.held.get((assumption_uuid, path), -1)


def assumption_releases(conn: sqlite3.Connection, assumption_uuids: Iterable[str]) -> AssumptionReleases:
    """The release trailers (`Releases-Assumption-Path`) on the Assumptions given, read against the commits holding each
    path: two queries, the second only where any release is found. A repair needs no reader of its own, since the index
    keeps a repaired path among the commit's `commit_assumptions` rows."""
    wanted = json_set(assumption_uuids)
    released = _latest_releases(conn, wanted)
    return AssumptionReleases(released, _latest_holds(conn, wanted) if released else {})


def committed_files(conn: sqlite3.Connection, root: Path, assumption_uuids: Iterable[str]) -> list[CommittedFile]:
    """The files committed under each Assumption, each with its first commit and whether it is present, moved (renames
    followed) or gone from the working tree. A file a commit repairs (`Repairs-Assumption-Path`) is committed under it
    from that commit; one a later commit releases (`Releases-Assumption-Path`), by the name it was committed under or the
    name it has now, is left out until a later commit names it again. Four queries at most, however many Assumptions.
    This is the one reader of an Assumption's files: the context tool's answer and the danger settings both read it."""
    assumption_uuids = list(assumption_uuids)
    starts = assumption_file_starts(conn, assumption_uuids)
    releases = assumption_releases(conn, assumption_uuids)
    later = paths_after_renames(conn, {(start.path, start.committed_at) for start in starts})
    found = []
    for start in starts:
        current = later[(start.path, start.committed_at)]
        if releases.drops(start.assumption_uuid, start.path, current):
            continue
        state = (PRESENT if current == start.path else MOVED) if (root / current).is_file() else GONE
        found.append(CommittedFile(start.assumption_uuid, start.path, start.commit_id, state, current))
    return found


def paths_after_renames(conn: sqlite3.Connection, starts: Iterable[tuple[str, int]]) -> dict[tuple[str, int], str]:
    """Where each (path, from when) is now, following every rename of it at or after that time, the last rename in the
    chain winning even within one second: one query."""
    wanted = sorted(set(starts))
    query = """
        WITH RECURSIVE names(start, since, path, at, depth) AS (
            SELECT json_extract(value, '$[0]'), json_extract(value, '$[1]'), json_extract(value, '$[0]'), json_extract(value, '$[1]'), 0
            FROM json_each(?)
            UNION SELECT names.start, names.since, r.new_path, r.renamed_at, names.depth + 1 FROM names
            JOIN main.path_renames r ON r.old_path = names.path AND r.renamed_at >= names.at AND names.depth < 64
        )
        SELECT start, since, path, max(depth) FROM names GROUP BY start, since"""
    found = {(path, at): path for path, at in wanted}
    for start, since, path, _ in conn.execute(query, (json.dumps(wanted),)):
        found[(str(start), int(since))] = str(path)
    return found


def commits_by_prefixes(conn: sqlite3.Connection, prefixes: Iterable[str]) -> dict[str, list[tuple[str, int, str]]]:
    """For each abbreviated commit hash, the indexed commits it may name: (commit, committed at, summary)."""
    wanted = sorted(set(prefixes))
    query = """SELECT j.key, c.commit_id, c.committed_at, c.summary FROM json_each(?) j
        JOIN main.commits c ON c.commit_id >= j.value AND c.commit_id < j.value || 'g'"""
    found: dict[str, list[tuple[str, int, str]]] = {}
    for position, commit_id, committed_at, summary in conn.execute(query, (json.dumps(wanted),)):
        found.setdefault(wanted[int(position)], []).append((str(commit_id), int(committed_at), str(summary)))
    return found


def history_counts(conn: sqlite3.Connection) -> tuple[int, int]:
    """(commits indexed, commits naming at least one Change)."""
    row = conn.execute("SELECT (SELECT count(*) FROM main.commits), (SELECT count(DISTINCT commit_id) FROM main.commit_changes)").fetchone()
    return int(row[0]), int(row[1])


def sections_of(conn: sqlite3.Connection, file_id: int) -> list[SectionSpan]:
    rows = conn.execute("SELECT heading, level, start_line, end_line FROM sections WHERE file_id = ? ORDER BY ordinal", (file_id,))
    return [SectionSpan(str(h), int(lv), int(s), int(e)) for h, lv, s, e in rows]


def skipped_files(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    return [
        (str(p), str(r)) for p, r in conn.execute("SELECT path, skipped_because FROM files WHERE skipped_because IS NOT NULL ORDER BY path")
    ]


def file_count(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT count(*) FROM files WHERE skipped_because IS NULL").fetchone()[0])


def consideration_folders(conn: sqlite3.Connection) -> list[str]:
    return [str(c) for (c,) in conn.execute("SELECT DISTINCT consideration FROM documents WHERE consideration IS NOT NULL")]


def sealed_relationships(conn: sqlite3.Connection, relations: Sequence[str]) -> list[tuple[str, bool, str, str]]:
    """(record UUID, ratified, relation, cited UUID) for every sealed record, one row per relationship (relation '' if none)."""
    placeholders = ",".join("?" * len(relations))
    query = (
        "SELECT d.document_uuid, d.ratified, coalesce(l.relation, ''), coalesce(l.cited_uuid, '') FROM documents d "
        f"LEFT JOIN links l ON l.file_id = d.file_id AND l.relation IN ({placeholders}) AND l.cited_uuid IS NOT NULL "
        "WHERE d.sealed = 1 AND d.document_uuid IS NOT NULL"
    )
    return [(str(u), bool(r), str(rel), str(c)) for u, r, rel, c in conn.execute(query, tuple(relations))]


def fetch(conn: sqlite3.Connection, query: str) -> tuple[list[str], list[tuple[object, ...]]]:
    cursor = conn.execute(query)
    return [column[0] for column in cursor.description or ()], [tuple(row) for row in cursor.fetchall()]
