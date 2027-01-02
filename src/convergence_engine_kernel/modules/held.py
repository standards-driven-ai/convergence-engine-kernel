"""The standard modules a repository holds in its own tree, and the check providers and procedures they offer it.

Effect: reads the repository's files. A standard module held in the repository (an engine's own checks, say) is pinned by the
commit being linted, as a selected standard module is pinned by its lock, so its provider may run in that repository's lint
when `.engine-lint.yaml` lists it. A manifest that is not in shape offers nothing here; `MODULE_MANIFEST` reports it.
"""

import os
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.document_kinds import read_declaration
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.modules.cache import CACHE_DIRECTORY
from convergence_engine_kernel.modules.manifest import (
    MANIFEST_FILE,
    CheckProviderDeclaration,
    ClosedQuestionProviderDeclaration,
    ModuleManifest,
    manifest_problems,
    parse_manifest,
)
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

SKIPPED_DIRECTORIES = frozenset({CACHE_DIRECTORY, "node_modules", "__pycache__"})


@dataclass(frozen=True)
class HeldProvider:
    module_slug: str
    module_directory: Path
    kind_names: frozenset[str]  # the kinds the standard module declares, whose documents the provider checks
    provider: CheckProviderDeclaration


@dataclass(frozen=True)
class HeldProcedures:
    module_slug: str
    module_directory: Path
    procedure_paths: tuple[str, ...]  # module-relative, as its manifest lists them


@dataclass(frozen=True)
class HeldClosedQuestionProvider:
    module_slug: str
    module_directory: Path
    kind_names: frozenset[str]
    provider: ClosedQuestionProviderDeclaration


def _held_manifests(
    root: Path, manifest_paths: Iterable[str], standings: frozenset[str]
) -> Iterator[tuple[ModuleManifest, Path, frozenset[str]]]:
    """Each standard module at `manifest_paths` (relative to `root`) whose manifest is in shape, its directory and its kinds."""
    for manifest_path in sorted(manifest_paths):
        directory = root / PurePosixPath(manifest_path).parent
        try:
            raw = load_yaml((root / manifest_path).read_text(encoding="utf-8"))
        except YAMLError:
            continue
        if manifest_problems(raw, standings):
            continue
        manifest = parse_manifest(raw)
        kind_names: frozenset[str] = frozenset()
        if manifest.document_kinds is not None and (directory / manifest.document_kinds).is_file():
            try:
                declaration = read_declaration((directory / manifest.document_kinds).read_text(encoding="utf-8"), manifest.document_kinds)
            except MalformedDocument:
                declaration = None
            if declaration is not None:
                kind_names = frozenset(kind["name"] for kind in declaration["kinds"])
        yield manifest, directory, kind_names


def held_providers(root: Path, manifest_paths: Iterable[str], standings: frozenset[str]) -> tuple[HeldProvider, ...]:
    """Every check provider of the standard modules at `manifest_paths` (relative to `root`) whose manifests are in shape."""
    return tuple(
        HeldProvider(manifest.module_slug, directory, kind_names, provider)
        for manifest, directory, kind_names in _held_manifests(root, manifest_paths, standings)
        for provider in manifest.check_providers
    )


def held_procedures(root: Path, manifest_paths: Iterable[str], standings: frozenset[str]) -> tuple[HeldProcedures, ...]:
    """The procedures each standard module at `manifest_paths` (relative to `root`) ships, for standard modules whose manifests are in
    shape and ship any, so the repository that holds a standard module checks its procedures where they are written."""
    return tuple(
        HeldProcedures(manifest.module_slug, directory, manifest.procedures)
        for manifest, directory, _ in _held_manifests(root, manifest_paths, standings)
        if manifest.procedures
    )


def held_closed_question_providers(
    root: Path, manifest_paths: Iterable[str], standings: frozenset[str]
) -> tuple[HeldClosedQuestionProvider, ...]:
    """Every closed-question provider of the standard modules at `manifest_paths` whose manifests are in shape."""
    return tuple(
        HeldClosedQuestionProvider(manifest.module_slug, directory, kind_names, provider)
        for manifest, directory, kind_names in _held_manifests(root, manifest_paths, standings)
        for provider in manifest.closed_question_providers
    )


def manifest_paths_in(paths: Iterable[str]) -> tuple[str, ...]:
    """The standard module manifests among a repository's paths; one at the root is not a standard module."""
    return tuple(path for path in paths if PurePosixPath(path).name == MANIFEST_FILE and "/" in path)


def held_check_ids(root: Path, standings: frozenset[str]) -> frozenset[str]:
    """The check IDs of every provider the repository's own standard modules offer, which `.engine-lint.yaml` may set."""
    found = []
    for directory, subdirectories, file_names in os.walk(root):
        subdirectories[:] = [name for name in subdirectories if not name.startswith(".") and name not in SKIPPED_DIRECTORIES]
        if MANIFEST_FILE in file_names and Path(directory) != root:
            found.append((Path(directory) / MANIFEST_FILE).relative_to(root).as_posix())
    return frozenset(check_id for held in held_providers(root, found, standings) for check_id in held.provider.check_ids)
