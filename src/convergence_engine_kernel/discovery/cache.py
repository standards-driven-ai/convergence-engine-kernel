"""The machine's cache of fetched catalogs and of engines and standards repositories read directly, in SQLite.

Derived data only: every row came from a catalog or an engine's own files and can be fetched again, so a cache of
another schema version is rebuilt empty rather than migrated. One cache per machine, shared by every repository.
"""

import datetime
import os
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.discovery.catalog import Catalog
from convergence_engine_kernel.discovery.manifest import EngineManifest, StandardsRepository
from convergence_engine_kernel.engine_bounds import Bound, EngineScope

SCHEMA_VERSION = "3"
CACHE_DIRECTORY_NAME = "convergence-engine"
CACHE_FILE = "catalogs.sqlite"
DIRECT_SOURCE_PREFIX = "direct:"  # the source of a repository read directly, not through a catalog
BUSY_TIMEOUT_SECONDS = 30
# What an engine provides, as `provided.provided_kind` and a hit's kind name it.
PROVIDED_RESULT_KIND = "result-kind"
PROVIDED_STANDARD = "standard"
PROVIDED_TOOL = "tool"

_SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE sources (
    source TEXT PRIMARY KEY,        -- a catalog's URL or absolute path, or direct:{repository}
    list_name TEXT,                 -- a catalog's list; NULL for a direct read
    as_of TEXT NOT NULL,            -- a catalog's generated_at, or the time an engine was read directly (UTC, ISO)
    fetched_at TEXT NOT NULL
);
CREATE TABLE engines (
    source TEXT NOT NULL REFERENCES sources(source) ON DELETE CASCADE,
    engine_uuid TEXT NOT NULL,
    engine_slug TEXT NOT NULL,
    engine_name TEXT NOT NULL,
    engine_purpose TEXT NOT NULL,
    engine_version TEXT NOT NULL,
    repository TEXT NOT NULL,
    engine_commit TEXT NOT NULL,
    PRIMARY KEY (source, engine_uuid)
);
CREATE TABLE provided (
    source TEXT NOT NULL,
    engine_uuid TEXT NOT NULL,
    provided_kind TEXT NOT NULL,    -- result-kind, standard or tool
    name TEXT NOT NULL,
    title TEXT NOT NULL,
    FOREIGN KEY (source, engine_uuid) REFERENCES engines(source, engine_uuid) ON DELETE CASCADE
);
CREATE TABLE bounds (
    source TEXT NOT NULL,
    engine_uuid TEXT NOT NULL,
    position INTEGER NOT NULL,      -- the order the engine lists them in
    bound_slug TEXT NOT NULL,
    statement TEXT NOT NULL,
    FOREIGN KEY (source, engine_uuid) REFERENCES engines(source, engine_uuid) ON DELETE CASCADE
);
CREATE TABLE standard_modules (
    source TEXT NOT NULL REFERENCES sources(source) ON DELETE CASCADE,
    module_uuid TEXT NOT NULL,
    module_slug TEXT NOT NULL,
    module_name TEXT NOT NULL,
    module_purpose TEXT NOT NULL,
    repository TEXT NOT NULL,       -- the standards repository that holds it
    repository_commit TEXT NOT NULL,
    PRIMARY KEY (source, module_uuid)
);
CREATE TABLE module_standards (
    source TEXT NOT NULL,
    module_uuid TEXT NOT NULL,
    name TEXT NOT NULL,             -- guideline:{slug} or pattern:{slug}
    title TEXT NOT NULL,
    FOREIGN KEY (source, module_uuid) REFERENCES standard_modules(source, module_uuid) ON DELETE CASCADE
);
"""


@dataclass(frozen=True)
class CachedEngine:
    source: str
    list_name: str | None
    as_of: datetime.datetime
    repository: str
    engine_commit: str
    engine_uuid: str
    engine_slug: str
    engine_name: str
    engine_purpose: str

    @property
    def commit(self) -> str:
        return self.engine_commit


@dataclass(frozen=True)
class CachedStandardModule:
    source: str
    list_name: str | None
    as_of: datetime.datetime
    repository: str  # the standards repository that holds it
    commit: str
    module_uuid: str
    module_slug: str
    module_name: str
    module_purpose: str


@dataclass(frozen=True)
class Hit:
    provider: CachedEngine | CachedStandardModule
    provided_kind: str  # engine, standard-module, result-kind, standard or tool
    name: str
    title: str


def default_cache_path() -> Path:
    base = os.environ.get("XDG_CACHE_HOME")
    return (Path(base) if base else Path.home() / ".cache") / CACHE_DIRECTORY_NAME / CACHE_FILE


def open_cache(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=BUSY_TIMEOUT_SECONDS, isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        version = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
    except sqlite3.DatabaseError:
        version = None
    if version is None or version[0] != SCHEMA_VERSION:
        for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
            conn.execute(f'DROP TABLE IF EXISTS "{table}"')
        conn.executescript(_SCHEMA)
        conn.execute("INSERT INTO meta VALUES ('schema_version', ?)", (SCHEMA_VERSION,))
    return conn


def _iso(moment: datetime.datetime) -> str:
    return moment.astimezone(datetime.UTC).isoformat(timespec="seconds")


def _provided_rows(engine: EngineManifest) -> Iterable[tuple[str, str, str]]:
    yield from ((PROVIDED_RESULT_KIND, kind, "") for kind in engine.produced_result_kinds)
    yield from ((PROVIDED_STANDARD, standard.cited_as, standard.title) for standard in engine.standards)
    yield from ((PROVIDED_TOOL, tool, "") for tool in engine.tools)


def _insert_engine(conn: sqlite3.Connection, source: str, engine: EngineManifest) -> None:
    conn.execute(
        "INSERT INTO engines VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            source,
            engine.engine_uuid,
            engine.engine_slug,
            engine.engine_name,
            engine.engine_purpose,
            engine.engine_version,
            engine.repository,
            engine.commit,
        ),
    )
    conn.executemany("INSERT INTO provided VALUES (?, ?, ?, ?, ?)", [(source, engine.engine_uuid, *row) for row in _provided_rows(engine)])
    conn.executemany(
        "INSERT INTO bounds VALUES (?, ?, ?, ?, ?)",
        [(source, engine.engine_uuid, position, bound.bound_slug, bound.statement) for position, bound in enumerate(engine.bounds)],
    )


def _insert_standards_repository(conn: sqlite3.Connection, source: str, repository: StandardsRepository) -> None:
    for module in repository.standard_modules:
        conn.execute(
            "INSERT INTO standard_modules VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                source,
                module.module_uuid,
                module.module_slug,
                module.module_name,
                module.module_purpose,
                repository.repository,
                repository.commit,
            ),
        )
        conn.executemany(
            "INSERT INTO module_standards VALUES (?, ?, ?, ?)",
            [(source, module.module_uuid, standard.cited_as, standard.title) for standard in module.standards],
        )


def _store(
    conn: sqlite3.Connection,
    source: str,
    list_name: str | None,
    as_of: datetime.datetime,
    engines: Iterable[EngineManifest],
    now: datetime.datetime,
    repositories: Iterable[StandardsRepository] = (),
) -> None:
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute("DELETE FROM sources WHERE source = ?", (source,))
        conn.execute("INSERT INTO sources VALUES (?, ?, ?, ?)", (source, list_name, _iso(as_of), _iso(now)))
        for engine in engines:
            _insert_engine(conn, source, engine)
        for repository in repositories:
            _insert_standards_repository(conn, source, repository)
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise


def store_catalog(conn: sqlite3.Connection, source: str, catalog: Catalog, now: datetime.datetime) -> None:
    """Replace whatever the cache held from this catalog source."""
    _store(conn, source, catalog.list_name, catalog.generated_at, catalog.engines, now, catalog.standards_repositories)


def store_direct_read(conn: sqlite3.Connection, found: EngineManifest | StandardsRepository, now: datetime.datetime) -> None:
    """A repository read directly: newer than any catalog entry for what it holds, until a newer catalog arrives."""
    if isinstance(found, EngineManifest):
        _store(conn, DIRECT_SOURCE_PREFIX + found.repository, None, now, [found], now)
    else:
        _store(conn, DIRECT_SOURCE_PREFIX + found.repository, None, now, [], now, [found])


def catalog_sources(conn: sqlite3.Connection) -> list[str]:
    return [row[0] for row in conn.execute("SELECT source FROM sources WHERE list_name IS NOT NULL ORDER BY source")]


# An engine's newest source wins; at the same time, a direct read wins over a catalog, since it was read after it.
_LATEST_ENGINES = """
SELECT source, list_name, as_of, repository, engine_commit, engine_uuid, engine_slug, engine_name, engine_purpose FROM (
    SELECT e.*, s.list_name, s.as_of, ROW_NUMBER() OVER (
        PARTITION BY e.engine_uuid ORDER BY s.as_of DESC, s.list_name IS NULL DESC, s.fetched_at DESC
    ) AS newest
    FROM engines e JOIN sources s ON s.source = e.source
) WHERE newest = 1
"""


def _engine(row: tuple[str, ...]) -> CachedEngine:
    source, list_name, as_of, repository, commit, uuid, slug, name, purpose = row
    return CachedEngine(source, list_name, datetime.datetime.fromisoformat(as_of), repository, commit, uuid, slug, name, purpose)


# The same rule for a standard module.
_LATEST_STANDARD_MODULES = """
SELECT source, list_name, as_of, repository, repository_commit, module_uuid, module_slug, module_name, module_purpose FROM (
    SELECT m.*, s.list_name, s.as_of, ROW_NUMBER() OVER (
        PARTITION BY m.module_uuid ORDER BY s.as_of DESC, s.list_name IS NULL DESC, s.fetched_at DESC
    ) AS newest
    FROM standard_modules m JOIN sources s ON s.source = m.source
) WHERE newest = 1
"""


def latest_standard_modules(conn: sqlite3.Connection) -> list[CachedStandardModule]:
    """Each standard module once, from the newest source that lists it."""
    rows = conn.execute(_LATEST_STANDARD_MODULES)
    modules = [
        CachedStandardModule(source, list_name, datetime.datetime.fromisoformat(as_of), repository, commit, uuid, slug, name, purpose)
        for source, list_name, as_of, repository, commit, uuid, slug, name, purpose in rows
    ]
    return sorted(modules, key=lambda module: module.module_slug)


def latest_engines(conn: sqlite3.Connection) -> list[CachedEngine]:
    """Each engine once, from the newest source that lists it."""
    return sorted((_engine(row) for row in conn.execute(_LATEST_ENGINES)), key=lambda engine: engine.engine_slug)


def engine_scope(conn: sqlite3.Connection, engine: CachedEngine) -> EngineScope:
    """The result kinds a cached engine produces and the bounds it states, from the source it was cached from."""
    key = (engine.source, engine.engine_uuid)
    kinds = conn.execute(
        "SELECT name FROM provided WHERE source = ? AND engine_uuid = ? AND provided_kind = ? ORDER BY name", (*key, PROVIDED_RESULT_KIND)
    )
    bounds = conn.execute("SELECT bound_slug, statement FROM bounds WHERE source = ? AND engine_uuid = ? ORDER BY position", key)
    return EngineScope(
        engine.engine_uuid,
        engine.engine_slug,
        tuple(kind for (kind,) in kinds),
        tuple(Bound(slug, statement) for slug, statement in bounds),
    )


def latest_engine_scopes(conn: sqlite3.Connection) -> list[EngineScope]:
    """Each cached engine's scope, from its newest source, by engine slug: what the steward routes by."""
    return [engine_scope(conn, engine) for engine in latest_engines(conn)]


def find(conn: sqlite3.Connection, words: list[str]) -> list[Hit]:
    """What any cached engine or standard module provides whose name or title holds every word (ignoring case), from
    each one's newest source; an engine or standard module whose slug, name or purpose holds every word is a hit of its
    own."""
    lowered = [word.lower() for word in words]
    hits: list[Hit] = []
    for engine in latest_engines(conn):
        about = f"{engine.engine_slug} {engine.engine_name} {engine.engine_purpose}".lower()
        if all(word in about for word in lowered):
            hits.append(Hit(engine, "engine", f"engine:{engine.engine_slug}", engine.engine_purpose))
        rows = conn.execute(
            "SELECT provided_kind, name, title FROM provided WHERE source = ? AND engine_uuid = ? ORDER BY provided_kind, name",
            (engine.source, engine.engine_uuid),
        )
        hits += [Hit(engine, kind, name, title) for kind, name, title in rows if all(word in f"{name} {title}".lower() for word in lowered)]
    for module in latest_standard_modules(conn):
        about = f"{module.module_slug} {module.module_name} {module.module_purpose}".lower()
        if all(word in about for word in lowered):
            hits.append(Hit(module, "standard-module", f"standard-module:{module.module_slug}", module.module_purpose))
        rows = conn.execute(
            "SELECT name, title FROM module_standards WHERE source = ? AND module_uuid = ? ORDER BY name",
            (module.source, module.module_uuid),
        )
        hits += [Hit(module, "standard", name, title) for name, title in rows if all(word in f"{name} {title}".lower() for word in lowered)]
    return hits
