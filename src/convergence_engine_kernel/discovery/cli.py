"""engine-catalog: find the tools and standards other engines and standard modules provide, through one catalog per list.

`generate` builds a catalog from a list of engines and standards repositories (for a list's publisher), and refuses a
list in which two engines produce the same result kind. `fetch` and
`refresh` bring catalogs into this machine's cache; `find` searches it; `read-engine` reads one engine or standards
repository directly when its entry looks stale.
"""

import argparse
import datetime
import sqlite3
import sys
from pathlib import Path

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.discovery import cache, operations, sources
from convergence_engine_kernel.discovery.catalog import ListedEngine, parse_engine_list, render_catalog
from convergence_engine_kernel.discovery.manifest import EngineManifest
from convergence_engine_kernel.discovery.overlap import result_kind_overlaps
from convergence_engine_kernel.errors import KernelError

EXIT_NOT_FOUND = 1
EXIT_ERROR = 2


def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine-catalog", description=__doc__.split("\n\n")[0])
    parser.add_argument("--cache", type=Path, default=None, help=f"the cache file (default: {cache.default_cache_path()})")
    commands = parser.add_subparsers(dest="command", required=True)

    generate = commands.add_parser(
        "generate", help="build one catalog from a list of engines and standards repositories, reading each repository"
    )
    generate.add_argument("--list", required=True, type=Path, help="the list: YAML with list_name and engines, each {repository, ref}")
    generate.add_argument("--out", required=True, type=Path, help="where to write the catalog")

    fetch = commands.add_parser("fetch", help="fetch a catalog (an https URL or a local file) into the cache")
    fetch.add_argument("source", nargs="+", help="each catalog's https URL or path")

    commands.add_parser("refresh", help="fetch every cached catalog again")

    find = commands.add_parser(
        "find",
        help="what cached engines and standard modules provide: engines, standard modules, tools, result kinds, and "
        "standards (guidelines and patterns)",
    )
    find.add_argument("words", nargs="+", help="every word must appear in the name or title")
    find.add_argument(
        "--stale-after-days", type=int, default=operations.DEFAULT_STALE_AFTER.days, help="mark a source older than this stale"
    )
    find.add_argument(
        "--check-current", action="store_true", help="ask each hit's repository for its head (one git ls-remote per repository)"
    )

    read = commands.add_parser("read-engine", help="the fallback: read one engine or standards repository and cache it")
    read.add_argument("repository", help="an https or ssh git URL, or a local repository")
    read.add_argument("--ref", default=None, help="a branch or tag (default: the repository's default branch)")

    commands.add_parser("list", help="every cached engine and standard module, from its newest source")
    return parser


def _generate(arguments: argparse.Namespace) -> int:
    engine_list = parse_engine_list(arguments.list.read_text(encoding="utf-8"), str(arguments.list))
    catalog = operations.generate_catalog(engine_list, _now())
    overlaps = result_kind_overlaps(engine.scope for engine in catalog.engines)
    if overlaps:
        for overlap in overlaps:
            print(f"overlap: {overlap.describe()}", file=sys.stderr)
        print(f"engine-catalog: {arguments.out} not written: the engines of one list overlap", file=sys.stderr)
        return EXIT_ERROR
    replace_atomically(arguments.out, render_catalog(catalog))
    modules = sum(len(repository.standard_modules) for repository in catalog.standards_repositories)
    print(f"{arguments.out}: {len(catalog.engines)} engine(s), {modules} standard module(s) at {catalog.generated_at.isoformat()}")
    for item in catalog.unreadable:
        print(f"unreadable: {item.repository}: {item.reason}", file=sys.stderr)
    return EXIT_ERROR if catalog.unreadable else 0


def _describe_staleness(found: operations.FoundItem) -> str:
    notes = []
    if found.staleness.old:
        notes.append("source old")
    if found.staleness.moved:
        notes.append("repository has moved")
    return f"  STALE ({', '.join(notes)}): engine-catalog read-engine {found.hit.provider.repository}" if notes else ""


def _find(conn: sqlite3.Connection, arguments: argparse.Namespace) -> int:
    current = sources.current_commit if arguments.check_current else None
    found = operations.find_provided(conn, arguments.words, _now(), datetime.timedelta(days=arguments.stale_after_days), current)
    if not found:
        print(f"nothing cached matches {' '.join(arguments.words)}; fetch a catalog first (engine-catalog fetch …)", file=sys.stderr)
        return EXIT_NOT_FOUND
    for item in found:
        provider = item.hit.provider
        origin = f"catalog {provider.list_name}" if provider.list_name else "read directly"
        title = f": {item.hit.title}" if item.hit.title else ""
        print(f"{item.hit.provided_kind} {item.hit.name}{title}")
        if isinstance(provider, cache.CachedEngine):
            where = f"engine:{provider.engine_slug} ({provider.repository} at {provider.commit[:12]};"
        else:
            where = f"standard-module:{provider.module_slug} (standards repository {provider.repository} at {provider.commit[:12]};"
        print(f"  from {where} {origin}, as of {provider.as_of:%Y-%m-%d})")
        staleness = _describe_staleness(item)
        if staleness:
            print(staleness)
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        if arguments.command == "generate":
            return _generate(arguments)
        conn = cache.open_cache(arguments.cache or cache.default_cache_path())
        if arguments.command == "fetch":
            for source in arguments.source:
                catalog = operations.fetch_catalog(conn, source, _now())
                modules = sum(len(repository.standard_modules) for repository in catalog.standards_repositories)
                counts = f"{len(catalog.engines)} engine(s), {modules} standard module(s)"
                print(f"{source}: {catalog.list_name}, {counts}, generated {catalog.generated_at:%Y-%m-%d}")
            return 0
        if arguments.command == "refresh":
            failed = 0
            for source, outcome in operations.refresh_catalogs(conn, _now()):
                if isinstance(outcome, KernelError):
                    failed += 1
                    print(f"{source}: kept the cached copy; {outcome}", file=sys.stderr)
                else:
                    print(f"{source}: {len(outcome.engines)} engine(s), generated {outcome.generated_at:%Y-%m-%d}")
            return EXIT_ERROR if failed else 0
        if arguments.command == "find":
            return _find(conn, arguments)
        if arguments.command == "read-engine":
            found = operations.read_directly(conn, ListedEngine(arguments.repository, arguments.ref), _now())
            if isinstance(found, EngineManifest):
                print(f"engine:{found.engine_slug} at {found.commit[:12]}: {len(found.standards)} standard(s), {len(found.tools)} tool(s)")
            else:
                print(f"standards repository {found.repository} at {found.commit[:12]}: {len(found.standard_modules)} standard module(s)")
            return 0
        for cached in cache.latest_engines(conn):
            origin = f"catalog {cached.list_name}" if cached.list_name else "read directly"
            print(f"engine:{cached.engine_slug}  {cached.engine_name}  ({origin}, as of {cached.as_of:%Y-%m-%d})")
        for module in cache.latest_standard_modules(conn):
            origin = f"catalog {module.list_name}" if module.list_name else "read directly"
            print(f"standard-module:{module.module_slug}  {module.module_name}  ({origin}, as of {module.as_of:%Y-%m-%d})")
        return 0
    except KernelError as error:
        print(f"engine-catalog: {error}", file=sys.stderr)
        return EXIT_ERROR
