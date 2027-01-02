"""Projects: directories below a repository's root that hold a selection of their own, and what is in force in each.

A workspace may hold several projects (three platforms in different ecosystems, say). The root's selection holds for the
whole repository; a project's selection adds standard modules, replaces a root standard module that does the same job
(the same standard module, slug or slot), or leaves one out (`without`). What results is in force for every path inside
that project, and the project's lock lists it, so a tool given that lock sees one standard module per slot and never
another project's.

`project_directories` and `project_of` read the file tree; `in_force` is pure.
"""

import os
from collections.abc import Callable, Sequence
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument, ModuleResolutionFailed
from convergence_engine_kernel.modules.bundles import unused_without
from convergence_engine_kernel.modules.cache import CACHE_DIRECTORY
from convergence_engine_kernel.modules.manifest import ModuleManifest, ModuleReference
from convergence_engine_kernel.modules.selection import LOCK_FILE, SELECTION_FILE
from convergence_engine_kernel.modules.slots import SlotVocabulary, replaces

# Never searched for projects: tool and dependency directories, and every directory whose name starts with a dot.
SKIPPED_DIRECTORIES = frozenset({CACHE_DIRECTORY, "node_modules", "__pycache__"})


def project_directories(root: Path) -> tuple[str, ...]:
    """Every directory below `root` holding a `selected-modules.yaml`, relative to `root`, in path order.
    A project never sits inside another."""
    found = []
    for directory, subdirectories, file_names in os.walk(root):
        subdirectories[:] = sorted(name for name in subdirectories if not name.startswith(".") and name not in SKIPPED_DIRECTORIES)
        relative = Path(directory).relative_to(root).as_posix()
        if relative != "." and SELECTION_FILE in file_names:
            found.append(relative)
    nested = [project for project in found if any(project.startswith(other + "/") for other in found)]
    if nested:
        raise MalformedDocument(f"a project never sits inside another, but {', '.join(nested)} does; keep one {SELECTION_FILE}")
    return tuple(sorted(found))


def project_of(relative: str, projects: Sequence[str]) -> str | None:
    """The project a repository path is in, or None when it is governed by the root's selection alone."""
    return next((project for project in projects if relative == project or relative.startswith(project + "/")), None)


def checked_project_directory(root: Path, project: str) -> str:
    """A project named on the command line, as a path relative to the root: an existing directory below it."""
    path = PurePosixPath(project)
    if path.is_absolute() or ".." in path.parts or project in ("", ".") or any(part.startswith(".") for part in path.parts):
        raise InvalidArgument(f"--project {project} must be a directory below the repository's root, named relative to it")
    if not (root / path).is_dir():
        raise InvalidArgument(f"--project {project} is not a directory in {root}")
    return path.as_posix()


def lock_path(root: Path, project: str | None) -> Path:
    """The lock that lists what is in force at the root, or in a project."""
    return root / project / LOCK_FILE if project else root / LOCK_FILE


def in_force[InForce](
    root_modules: Sequence[InForce],
    project_modules: Sequence[InForce],
    without: Sequence[ModuleReference],
    manifest: Callable[[InForce], ModuleManifest],
    vocabulary: SlotVocabulary,
    declined: frozenset[str] = frozenset(),
) -> list[InForce]:
    """The standard modules in force in a project: the root's, less those the project leaves out and those a project standard module
    replaces (the same UUID, the same slug, or a slot they share that takes one standard module, or one per variant where they
    share one), then the project's own. `declined` holds the `without` entries a project's bundle member used."""
    root_uuids = frozenset(manifest(module).module_uuid for module in root_modules)
    unknown = unused_without(tuple(without), declined, root_uuids)
    if unknown:
        raise ModuleResolutionFailed(f"without names {', '.join(unknown)}, which neither the root nor a selected bundle holds")
    left_out = {reference.module_uuid for reference in without}
    replacing = [manifest(module) for module in project_modules]
    kept = [
        module
        for module in root_modules
        if manifest(module).module_uuid not in left_out and not any(replaces(entry, manifest(module), vocabulary) for entry in replacing)
    ]
    return [*kept, *project_modules]
