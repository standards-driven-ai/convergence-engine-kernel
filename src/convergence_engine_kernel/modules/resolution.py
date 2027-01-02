"""Resolving a selected standard module at its pin, exactly as selected, or failing loudly.

Composed: reads a source through `ModuleSourceReader` and decides nothing of its own beyond the rules stated here.
A standard module is found by its slug, from directory names alone, and must carry the selected UUID; a slug that now names
another standard module, a standard module renamed, moved out of reach, superseded or retired, another version than selected, a tag that
moved since the lock, and an unmet requirement each stop resolution with a message naming what to do.
"""

import hashlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, Protocol

from convergence_engine_kernel.errors import ModuleResolutionFailed
from convergence_engine_kernel.modules.bundles import BUNDLE_FILE, BundleManifest, bundle_problems, parse_bundle
from convergence_engine_kernel.modules.cache import content_digest, files_in_archive
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE, ModuleManifest, manifest_problems, parse_manifest
from convergence_engine_kernel.modules.selection import LockedBundle, LockedModule, SelectedBundle, SelectedModule
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml


class ModuleSourceReader(Protocol):
    url: str

    def resolve_rev(self, rev: str) -> str: ...

    def newest_release(self, module_slug: str) -> str | None: ...

    def fetch(self, commits: Iterable[str]) -> None: ...

    def prefetch(self, directories: Mapping[str, Iterable[str]]) -> None: ...

    def manifest_paths(self, commit: str) -> tuple[str, ...]: ...

    def named_paths(self, commit: str, file_name: str) -> tuple[str, ...]: ...

    def read(self, commit: str, path: str) -> bytes: ...

    def tree(self, commit: str, path: str) -> str: ...

    def archive(self, commit: str, path: str) -> bytes: ...


class ModuleNotFound(ModuleResolutionFailed):
    """No directory at the commit is named for the slug."""


@dataclass(frozen=True)
class ResolvedModule:
    locked: LockedModule
    manifest: ModuleManifest
    files: dict[str, bytes]


def _raw_manifest(source: ModuleSourceReader, commit: str, path: str) -> Any:
    try:
        return load_yaml(source.read(commit, path).decode("utf-8"))
    except (YAMLError, UnicodeDecodeError) as error:
        raise ModuleResolutionFailed(f"{path} at {commit} does not parse: {str(error).splitlines()[0]}") from error


def checked_manifest(raw: Any, where: str, standings: frozenset[str]) -> ModuleManifest:
    problems = manifest_problems(raw, standings)
    if problems:
        raise ModuleResolutionFailed(f"{where}: " + "; ".join(problems))
    return parse_manifest(raw)


def _renamed_to(source: ModuleSourceReader, commit: str, paths: Iterable[str], module_uuid: str) -> str | None:
    """The slug a standard module now carries, found by reading every manifest; only when its own slug finds nothing."""
    for path in paths:
        raw = _raw_manifest(source, commit, path)
        if isinstance(raw, dict) and raw.get("module_uuid") == module_uuid:
            return str(raw.get("module_slug"))
    return None


def directories_named(source: ModuleSourceReader, commit: str, module_slug: str) -> list[str]:
    """The standard module directories at the commit named for the slug, from directory entries alone."""
    return [str(PurePosixPath(path).parent) for path in source.manifest_paths(commit) if PurePosixPath(path).parent.name == module_slug]


def find_module(
    source: ModuleSourceReader, commit: str, module_slug: str, at: str, standings: frozenset[str]
) -> tuple[str, ModuleManifest]:
    """The directory named for the slug at the commit, and its manifest; the slug must be in one place only."""
    named = [f"{directory}/{MANIFEST_FILE}" for directory in directories_named(source, commit, module_slug)]
    if len(named) > 1:
        raise ModuleResolutionFailed(f"{at} holds the slug {module_slug} in several places: {', '.join(named)}")
    if not named:
        raise ModuleNotFound(f"no standard module {module_slug} at {at}")
    manifest_path = named[0]
    source.prefetch({commit: [str(PurePosixPath(manifest_path).parent)]})
    manifest = checked_manifest(_raw_manifest(source, commit, manifest_path), f"{manifest_path} at {at}", standings)
    if manifest.module_slug != module_slug:
        raise ModuleResolutionFailed(f"{manifest_path} at {at} declares the slug {manifest.module_slug}, not its directory's name")
    return str(PurePosixPath(manifest_path).parent), manifest


def locate_module(
    source: ModuleSourceReader, commit: str, selected: SelectedModule, standings: frozenset[str]
) -> tuple[str, ModuleManifest]:
    """The standard module's directory at the commit and its manifest, found by slug and confirmed by UUID."""
    at = f"{source.url} at {selected.rev}"
    try:
        directory, manifest = find_module(source, commit, selected.module_slug, at, standings)
    except ModuleNotFound:
        renamed = _renamed_to(source, commit, source.manifest_paths(commit), selected.module_uuid)
        if renamed is not None:
            raise ModuleResolutionFailed(
                f"standard module {selected.module_uuid} is named {renamed} at {at}, not {selected.module_slug}; "
                "if the rename is intended, select it by its new slug"
            ) from None
        raise ModuleNotFound(f"no standard module {selected.reference.label()} at {at}") from None
    if manifest.module_uuid != selected.module_uuid:
        raise ModuleResolutionFailed(
            f"the slug {selected.module_slug} at {at} is standard module {manifest.module_uuid}, not the selected {selected.module_uuid}; "
            "a slug and a UUID name one standard module together, so check which standard module is meant"
        )
    return directory, manifest


def _check_pinned(manifest: ModuleManifest, selected: SelectedModule, at: str) -> None:
    if manifest.standing == "superseded" and manifest.successor_module is not None:
        raise ModuleResolutionFailed(
            f"{selected.module_slug} is superseded at {at} by {manifest.successor_module.label()}; select that instead"
        )
    if manifest.standing == "retired":
        raise ModuleResolutionFailed(f"{selected.module_slug} is retired at {at}, with no successor; remove it from the selection")


def module_files(source: ModuleSourceReader, commit: str, directory: str, manifest: ModuleManifest) -> dict[str, bytes]:
    files = files_in_archive(source.archive(commit, directory))
    missing = [path for path in (MANIFEST_FILE, *manifest.provided_paths()) if path not in files]
    if missing:
        raise ModuleResolutionFailed(f"{manifest.module_slug} at {commit} lacks files its manifest provides: {', '.join(missing)}")
    return files


def resolve_module(
    source: ModuleSourceReader,
    selected: SelectedModule,
    source_slug_url: tuple[str, str],
    previous: LockedModule | None,
    accept_moved_rev: bool,
    standings: frozenset[str],
) -> ResolvedModule:
    """Resolve one selected standard module. `previous` is its entry in the lock being replaced; a tag that now names another
    commit than it did there is refused unless `accept_moved_rev`."""
    source_slug, url = source_slug_url
    commit = source.resolve_rev(selected.rev)
    if previous is not None and (previous.url, previous.rev) == (url, selected.rev) and previous.commit != commit and not accept_moved_rev:
        raise ModuleResolutionFailed(
            f"{selected.rev} named {previous.commit} when {selected.module_slug} was locked and names {commit} now; "
            f"if that is intended, run `engine-module lock --update {selected.module_slug}`"
        )
    source.fetch([commit])
    directory, manifest = locate_module(source, commit, selected, standings)
    _check_pinned(manifest, selected, f"{url} at {selected.rev}")
    files = module_files(source, commit, directory, manifest)
    locked = LockedModule(
        module_slug=manifest.module_slug,
        module_uuid=manifest.module_uuid,
        source_slug=source_slug,
        url=url,
        rev=selected.rev,
        commit=commit,
        path=directory,
        tree=source.tree(commit, directory),
        content_sha256=content_digest(files),
    )
    return ResolvedModule(locked=locked, manifest=manifest, files=files)


@dataclass(frozen=True)
class ResolvedBundle:
    wanted: SelectedBundle
    locked: LockedBundle
    manifest: BundleManifest


def resolve_bundle(
    source: ModuleSourceReader,
    wanted: SelectedBundle,
    source_slug_url: tuple[str, str],
    previous: LockedBundle | None,
    accept_moved_rev: bool,
    standings: frozenset[str],
) -> ResolvedBundle:
    """Resolve one selected bundle, found as a standard module is: by its directory's name, confirmed by UUID, never ended."""
    source_slug, url = source_slug_url
    at = f"{url} at {wanted.rev}"
    commit = source.resolve_rev(wanted.rev)
    if previous is not None and (previous.url, previous.rev) == (url, wanted.rev) and previous.commit != commit and not accept_moved_rev:
        raise ModuleResolutionFailed(
            f"{wanted.rev} named {previous.commit} when the bundle {wanted.bundle_slug} was locked and names {commit} now; "
            f"if that is intended, run `engine-module lock --update {wanted.bundle_slug}`"
        )
    source.fetch([commit])
    path, text, manifest = find_bundle(source, commit, wanted.bundle_slug, at, standings)
    if (manifest.bundle_uuid, manifest.bundle_slug) != (wanted.bundle_uuid, wanted.bundle_slug):
        raise ModuleResolutionFailed(
            f"{path} at {at} is the bundle {manifest.bundle_slug} ({manifest.bundle_uuid}), not the selected {wanted.label()}"
        )
    locked = LockedBundle(
        bundle_slug=wanted.bundle_slug,
        bundle_uuid=wanted.bundle_uuid,
        source_slug=source_slug,
        url=url,
        rev=wanted.rev,
        commit=commit,
        path=str(PurePosixPath(path).parent),
        content_sha256=hashlib.sha256(text).hexdigest(),
    )
    return ResolvedBundle(wanted=wanted, locked=locked, manifest=manifest)


def find_bundle(
    source: ModuleSourceReader, commit: str, bundle_slug: str, at: str, standings: frozenset[str]
) -> tuple[str, bytes, BundleManifest]:
    """The bundle named `bundle_slug` at a fetched commit, found by its directory's name: its `bundle.yaml`'s path, text
    and manifest. Refused where it is in no place or several, malformed, superseded or retired."""
    named = [path for path in source.named_paths(commit, BUNDLE_FILE) if PurePosixPath(path).parent.name == bundle_slug]
    if len(named) != 1:
        found = "in several places: " + ", ".join(named) if named else "nowhere"
        raise ModuleResolutionFailed(f"the bundle {bundle_slug} is {found} at {at}")
    source.prefetch({commit: [str(PurePosixPath(named[0]).parent)]})
    text = source.read(commit, named[0])
    raw = _raw_manifest(source, commit, named[0])
    problems = bundle_problems(raw, standings)
    if problems:
        raise ModuleResolutionFailed(f"{named[0]} at {at}: " + "; ".join(problems))
    manifest = parse_bundle(raw)
    if manifest.standing == "superseded" and manifest.successor_bundle is not None:
        raise ModuleResolutionFailed(f"the bundle {bundle_slug} is superseded at {at} by {manifest.successor_bundle[1]}; select that")
    if manifest.standing == "retired":
        raise ModuleResolutionFailed(f"the bundle {bundle_slug} is retired at {at}; remove it from the selection")
    return named[0], text, manifest
