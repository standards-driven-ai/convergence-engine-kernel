"""The use-cases of cross-engine discovery: generate a catalog, fetch one into the cache, find what engines provide, and
read one engine directly when its catalog entry looks stale."""

import datetime
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.discovery import cache, sources
from convergence_engine_kernel.discovery.catalog import Catalog, EngineList, ListedEngine, Unreadable, parse_catalog
from convergence_engine_kernel.discovery.manifest import EngineManifest, StandardsRepository
from convergence_engine_kernel.discovery.sources import Provided
from convergence_engine_kernel.errors import SourceUnreachable

DEFAULT_STALE_AFTER = datetime.timedelta(days=30)

RepositoryReader = Callable[[ListedEngine], Provided]
CommitReader = Callable[[ListedEngine], str]


def generate_catalog(engine_list: EngineList, now: datetime.datetime, read: RepositoryReader = sources.read_repository) -> Catalog:
    """Every listed engine's or standards repository's manifest; one that cannot be read is named in `unreadable` with
    why, never dropped."""
    engines: list[EngineManifest] = []
    repositories: list[StandardsRepository] = []
    unreadable: list[Unreadable] = []
    for listed in engine_list.engines:
        try:
            found = read(listed)
        except SourceUnreachable as error:
            unreadable.append(Unreadable(listed.repository, str(error)))
            continue
        if isinstance(found, EngineManifest):
            engines.append(found)
        else:
            repositories.append(found)
    generated_at = now.astimezone(datetime.UTC).replace(microsecond=0)
    return Catalog(engine_list.list_name, generated_at, tuple(engines), tuple(unreadable), tuple(repositories))


def normalized_source(source: str) -> str:
    """A catalog source as the cache keys it: a URL as given, a local file by its absolute path."""
    return source if "://" in source else str(Path(source).expanduser().resolve())


def fetch_catalog(
    conn: sqlite3.Connection, source: str, now: datetime.datetime, fetch: Callable[[str], str] = sources.fetch_catalog_text
) -> Catalog:
    key = normalized_source(source)
    catalog = parse_catalog(fetch(key), key)
    cache.store_catalog(conn, key, catalog, now)
    return catalog


def refresh_catalogs(
    conn: sqlite3.Connection, now: datetime.datetime, fetch: Callable[[str], str] = sources.fetch_catalog_text
) -> list[tuple[str, Catalog | SourceUnreachable]]:
    """Fetch every catalog the cache holds again; a source that fails keeps its cached copy and is reported."""
    results: list[tuple[str, Catalog | SourceUnreachable]] = []
    for source in cache.catalog_sources(conn):
        try:
            results.append((source, fetch_catalog(conn, source, now, fetch)))
        except SourceUnreachable as error:
            results.append((source, error))
    return results


@dataclass(frozen=True)
class Staleness:
    old: bool  # its source is older than the limit
    moved: bool | None  # the repository's head is not the commit cached; None when not checked or not reachable


@dataclass(frozen=True)
class FoundItem:
    hit: cache.Hit
    staleness: Staleness


def find_provided(
    conn: sqlite3.Connection,
    words: list[str],
    now: datetime.datetime,
    stale_after: datetime.timedelta = DEFAULT_STALE_AFTER,
    current: CommitReader | None = None,
) -> list[FoundItem]:
    """What cached engines and standard modules provide that matches every word, each marked stale when its source is
    old or, when `current` is given, when its repository has moved past the commit cached (one `git ls-remote` per
    repository hit)."""
    hits = cache.find(conn, words)
    moved: dict[str, bool | None] = {}
    if current is not None:
        for repository, commit in {(hit.provider.repository, hit.provider.commit) for hit in hits}:
            try:
                moved[repository] = current(ListedEngine(repository, None)) != commit
            except SourceUnreachable:
                moved[repository] = None
    return [FoundItem(hit, Staleness(now - hit.provider.as_of > stale_after, moved.get(hit.provider.repository))) for hit in hits]


def read_directly(
    conn: sqlite3.Connection, listed: ListedEngine, now: datetime.datetime, read: RepositoryReader = sources.read_repository
) -> Provided:
    """The fallback: read one engine or standards repository from its own repository and cache it ahead of any older
    catalog entry."""
    found = read(listed)
    cache.store_direct_read(conn, found, now)
    return found
