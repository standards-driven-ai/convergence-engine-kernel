"""What standard modules require of one another: unmet requirements, rings, and how deep and wide each standard module's closure is.

Pure. `requires` has one meaning: the standard module's core cites statements or documents of the one it requires, or names a
facet that module's registry defines. A conditional part's citations name their modules in `cites_modules` instead.
A requirement names a standard module by UUID and slug, never a version, because the selecting repository's lock pins both. The
lock is closed over `requires` when it is written, so nothing reads `requires` at use time; a ring is refused wherever
it is found, and depth and closure size are reported, never capped.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.modules.manifest import ModuleManifest


def requirement_problems(manifests: Iterable[ModuleManifest]) -> list[str]:
    """Every requirement no standard module in force meets, or meets under another slug."""
    manifests = list(manifests)
    in_force = {manifest.module_uuid: manifest.module_slug for manifest in manifests}
    problems = []
    for manifest in manifests:
        for required in manifest.requires:
            if required.module_uuid not in in_force:
                problems.append(f"{manifest.module_slug} requires {required.label()}, which is not in force")
            elif in_force[required.module_uuid] != required.module_slug:
                problems.append(
                    f"{manifest.module_slug} requires {required.label()}, but that standard module is in force as "
                    f"{in_force[required.module_uuid]}"
                )
    return problems


def requirement_rings(manifests: Iterable[ModuleManifest]) -> list[str]:
    """Every ring of requirements among the standard modules, each named once, from its first standard module by slug."""
    by_uuid = {manifest.module_uuid: manifest for manifest in manifests}
    rings: set[tuple[str, ...]] = set()
    finished: set[str] = set()

    def walk(uuid: str, path: list[str]) -> None:
        if uuid in path:
            ring = path[path.index(uuid) :]
            slugs = [by_uuid[member].module_slug for member in ring]
            turn = slugs.index(min(slugs))
            rings.add(tuple(slugs[turn:] + slugs[:turn]))
            return
        if uuid in finished:
            return
        for required in by_uuid[uuid].requires:
            if required.module_uuid in by_uuid:
                walk(required.module_uuid, [*path, uuid])
        finished.add(uuid)

    for uuid in sorted(by_uuid, key=lambda uuid: by_uuid[uuid].module_slug):
        walk(uuid, [])
    return [
        f"a ring of requirements: {' -> '.join((*ring, ring[0]))}; a standard module never requires itself, directly or through others"
        for ring in sorted(rings)
    ]


@dataclass(frozen=True)
class Reach:
    depth: int  # the longest chain of requirements below the standard module; 0 when it requires nothing
    closure_size: int  # the standard modules it brings in, directly or through others, itself not counted


def reaches(manifests: Iterable[ModuleManifest]) -> Mapping[str, Reach]:
    """Each standard module's depth and closure size, by UUID, over standard modules with no ring among them. A requirement outside the
    given standard modules counts as one standard module that requires nothing."""
    by_uuid = {manifest.module_uuid: manifest for manifest in manifests}
    closures: dict[str, frozenset[str]] = {}
    depths: dict[str, int] = {}

    def visit(uuid: str) -> None:
        if uuid in depths:
            return
        below: set[str] = set()
        depth = 0
        for required in by_uuid[uuid].requires:
            below.add(required.module_uuid)
            if required.module_uuid in by_uuid:
                visit(required.module_uuid)
                below |= closures[required.module_uuid]
                depth = max(depth, depths[required.module_uuid] + 1)
            else:
                depth = max(depth, 1)
        closures[uuid], depths[uuid] = frozenset(below), depth

    for uuid in by_uuid:
        visit(uuid)
    return {uuid: Reach(depths[uuid], len(closures[uuid])) for uuid in by_uuid}
