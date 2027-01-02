"""engine-module: select standard modules, pin them, and keep the cache the kernel's tools load them from."""

import argparse
import sys
from pathlib import Path

from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.modules.facets import FacetInstanceInForce
from convergence_engine_kernel.modules.operations import (
    LockReport,
    add_bundle,
    add_modules,
    apply_engine_defaults,
    governing_lock,
    list_facet_instances,
    list_modules,
    lock_report,
    sync_modules,
    type_report,
)
from convergence_engine_kernel.modules.selection import LOCK_FILE, SELECTION_FILE, LockedModule
from convergence_engine_kernel.releases import displayed_version


def _pin(entry: LockedModule) -> str:
    """How a pin is shown: the release its tag names, else the commit's start."""
    return displayed_version(entry.version) if entry.version else f"commit {entry.commit[:12]}"


def _wanted(values: list[str], default_rev: str | None) -> list[tuple[str, str | None]]:
    """`slug` or `slug@rev`, each; a bare slug takes `--rev`, else its newest release."""
    wanted = []
    for value in values:
        slug, _, rev = value.partition("@")
        if not slug:
            raise InvalidArgument(f"{value} names no standard module")
        wanted.append((slug, rev or default_rev))
    return wanted


def _add(arguments: argparse.Namespace) -> int:
    wanted = _wanted(arguments.modules, arguments.rev)
    added = add_modules(arguments.root, wanted, arguments.source, arguments.url, project=arguments.project)
    where = f" in the project {arguments.project}" if arguments.project else ""
    for locked in added:
        print(f"engine-module: selected {locked.module_slug} {_pin(locked)} ({locked.module_uuid}) at {locked.commit}{where}")
    return 0


def _add_bundle(arguments: argparse.Namespace) -> int:
    locked = add_bundle(arguments.root, arguments.bundle, arguments.rev, arguments.source, arguments.url, project=arguments.project)
    where = f" in the project {arguments.project}" if arguments.project else ""
    print(f"engine-module: selected the bundle {locked.bundle_slug} at {locked.rev} ({locked.bundle_uuid}) at {locked.commit}{where}")
    return 0


def _print_report(report: LockReport) -> None:
    for notice in report.notices:
        print(f"engine-module: notice: {notice}")
    for module_slug, changes in sorted(report.altered.items()):
        print(f"engine-module: {module_slug} moved; its statements that changed, appeared or went:")
        for change in changes:
            print(f"  {change.change} {change.identifier}")


def _defaults(arguments: argparse.Namespace) -> int:
    applied = apply_engine_defaults(arguments.root, arguments.engine_file, project=arguments.project)
    if applied.bundle:
        print(f"engine-module: added the default bundle {applied.bundle}")
    for slug in applied.declined:
        print(f"engine-module: left out {slug}, whose slots were filled already")
    for label, slots in (("added the default for", applied.added), ("kept the standard module selected for", applied.kept)):
        for slot in slots:
            print(f"engine-module: {label} {slot}")
    for slot in applied.without_default:
        print(f"engine-module: {slot} has no default and nothing selected fills it")
    return 0


def _lock(arguments: argparse.Namespace) -> int:
    report = lock_report(arguments.root, frozenset(arguments.update))
    by_uuid = {entry.module_uuid: entry.module_slug for lock in report.locks.values() for entry in lock.modules}
    for project, lock in report.locks.items():
        print(f"{project or '(root)'}:")
        for entry in lock.modules:
            why = f", required by {by_uuid.get(entry.required_by, entry.required_by)}" if entry.required_by else ""
            print(f"  {entry.module_slug} {_pin(entry)} {entry.rev} -> {entry.commit}{why}")
    _print_report(report)
    print(f"engine-module: wrote {len(report.locks)} {LOCK_FILE}")
    return 0


def _types(arguments: argparse.Namespace) -> int:
    report = type_report(arguments.root, arguments.project, arguments.uses)
    for type_slug, provider in sorted(report.provided.items()):
        print(f"{type_slug}: provided by {provider}")
        for fulfilment in report.fulfilments.get(type_slug, ()):
            print(f"  {fulfilment}")
    for notice in report.notices:
        print(f"engine-module: notice: {notice}")
    for type_slug in report.unprovided:
        print(f"engine-module: a design uses the type {type_slug}, which no standard module in force provides")
    return 1 if report.unprovided else 0


def _which(arguments: argparse.Namespace) -> int:
    print(governing_lock(arguments.root, arguments.path))
    return 0


def _sync(arguments: argparse.Namespace) -> int:
    results = sync_modules(arguments.root)
    fetched = sum(1 for _, was_fetched in results if was_fetched)
    print(f"engine-module: {len(results)} standard module(s) in the cache, {fetched} fetched")
    return 0


def _list(arguments: argparse.Namespace) -> int:
    listings = list_modules(arguments.root, arguments.project)
    for listing in listings:
        entry = listing.locked
        print(f"{entry.module_slug} {_pin(entry)} ({entry.module_uuid})")
        print(f"  source {entry.source_slug} {entry.url} at {entry.rev} = {entry.commit}, {entry.path}")
        if listing.manifest is None:
            print("  not in the cache; run `engine-module sync`")
            continue
        manifest = listing.manifest
        provided = [
            ("fills slots", manifest.fills_slots),
            ("document kinds", (manifest.document_kinds,) if manifest.document_kinds else ()),
            ("templates", manifest.templates),
            ("check providers", tuple(provider.provider_slug for provider in manifest.check_providers)),
            ("guardrails", manifest.guardrails),
            ("requires", tuple(required.module_slug for required in manifest.requires)),
            ("classifications", tuple(f"{key} {', '.join(values)}" for key, values in manifest.classifications)),
            ("asserts facet instances", manifest.asserts_facet_instances),
            ("requires facet instances", manifest.requires_facet_instances),
            ("conditional parts for", tuple(entry.facet_instance_slug for entry in manifest.conditional_parts)),
            ("provides types", tuple(provided.type_slug for provided in manifest.provides_types)),
        ]
        for label, values in provided:
            if values:
                print(f"  {label}: {', '.join(values)}")
    if not listings:
        print(f"engine-module: nothing locked (no {LOCK_FILE})")
    facet_instances, slugs = list_facet_instances(arguments.root, arguments.project)
    for instance in facet_instances:
        print(f"facet instance {instance.facet_instance_slug} (facet type {instance.facet_type_slug})")
        print(f"  {_facet_instance_provenance(instance, slugs)}")
    return 0


def _facet_instance_provenance(instance: FacetInstanceInForce, slugs: dict[str, str]) -> str:
    """Where a facet instance is defined and what put it in force, as `engine-module list` shows it."""
    reasons = ["selected"] if instance.selected else []
    reasons += [f"listed by the bundle {slugs.get(instance.from_bundle, instance.from_bundle)}"] if instance.from_bundle else []
    reasons += [f"asserted by {', '.join(slugs.get(uuid, uuid) for uuid in instance.asserted_by)}"] if instance.asserted_by else []
    defined = slugs.get(instance.defined_by, instance.defined_by) if instance.defined_by else "this repository"
    return f"defined by {defined}; in force: {'; '.join(reasons)}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="engine-module",
        description=f"Select standard modules ({SELECTION_FILE}), pin them ({LOCK_FILE}) and keep their cache.",
    )
    parser.add_argument("--root", type=Path, default=Path("."), help="the repository that selects the standard modules (default: .)")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="select standard modules by slug, each at its release tag or a commit, then close and lock once")
    add.add_argument(
        "modules", nargs="+", metavar="MODULE", help="a standard module's slug, or slug@rev; with no rev, --rev or its newest release"
    )
    add.add_argument("--source", required=True, help="the source's slug in the selection")
    add.add_argument("--rev", help="the rev for every MODULE given without one: a full commit, or the standard module's release tag")
    add.add_argument("--url", help="the source's git URL, when the source is new to the selection")
    add.add_argument("--project", help="select it for this project (a directory below the root) instead of at the root")
    add.set_defaults(handler=_add)

    add_bundle_command = commands.add_parser(
        "add-bundle", help="select a bundle a source publishes, by slug at a tag or a commit, then close and lock once"
    )
    add_bundle_command.add_argument("bundle", metavar="BUNDLE", help="the bundle's slug: the name of its bundle.yaml's directory")
    add_bundle_command.add_argument("--rev", required=True, help="a tag or a full commit at the source")
    add_bundle_command.add_argument("--source", required=True, help="the source's slug in the selection")
    add_bundle_command.add_argument("--url", help="the source's git URL, when the source is new to the selection")
    add_bundle_command.add_argument("--project", help="select it for this project (a directory below the root) instead of at the root")
    add_bundle_command.set_defaults(handler=_add_bundle)

    defaults = commands.add_parser("defaults", help="add an engine's default standard module for each of its slots nothing selected fills")
    defaults.add_argument("engine_file", type=Path, help="the engine's engine.yaml")
    defaults.add_argument("--project", help="add them to this project's selection instead of the root's")
    defaults.set_defaults(handler=_defaults)

    lock = commands.add_parser("lock", help="resolve every pin, at the root and in every project, and write each lock and the cache")
    lock.add_argument(
        "--update", action="append", default=[], metavar="MODULE_SLUG", help="accept that this standard module's tag has moved"
    )
    lock.set_defaults(handler=_lock)

    types = commands.add_parser("types", help="show the type values in force, who provides and fulfils each, and check a design's uses")
    types.add_argument("--project", help="what is in force in this project instead of at the root")
    types.add_argument("--uses", nargs="*", default=[], metavar="TYPE_SLUG", help="type values a design uses; each must be provided")
    types.set_defaults(handler=_types)

    sync = commands.add_parser("sync", help="put every locked standard module in the cache, exactly as locked")
    sync.set_defaults(handler=_sync)

    listing = commands.add_parser("list", help="show what is in force, whether it is cached, and what each standard module provides")
    listing.add_argument("--project", help="what is in force in this project instead of at the root")
    listing.set_defaults(handler=_list)

    which = commands.add_parser("which", help="print the lock that lists what is in force for a path: its project's, else the root's")
    which.add_argument("path", type=Path)
    which.set_defaults(handler=_which)

    arguments = parser.parse_args(argv)
    arguments.root = arguments.root.resolve()
    try:
        exit_code: int = arguments.handler(arguments)
    except KernelError as error:
        print(f"engine-module: {error}", file=sys.stderr)
        return 2
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
