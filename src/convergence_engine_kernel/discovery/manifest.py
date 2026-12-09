"""What one repository provides, read from its own files: an engine's identity, the standards it holds and the tools it
installs; or a standards repository's standard modules, each with the standards it holds.

Pure: takes the files' texts and returns the manifest. The repository owns every fact here; the catalog only copies them.
"""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.engine_bounds import Bound, EngineScope, bounds_of
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

IDENTITY_FIELDS = ("engine_uuid", "engine_slug", "engine_name", "engine_purpose", "engine_version")
# Where a standards repository keeps its standard modules, each a directory holding its manifest.
STANDARD_MODULES_DIRECTORY = "standard-modules"
STANDARD_MODULE_FIELDS = ("module_uuid", "module_slug", "module_name", "module_purpose")
# The record kinds a catalog lists as standards, by the directory each lives in and its slug field.
REPOSITORY_ROOT = PurePosixPath()
STANDARD_DIRECTORIES = {"guidelines": ("guideline", "guideline_slug"), "patterns": ("pattern", "pattern_slug")}


@dataclass(frozen=True)
class ProvidedStandard:
    cited_as: str  # `guideline:{slug}` or `pattern:{slug}`
    title: str


@dataclass(frozen=True)
class EngineManifest:
    repository: str  # where the engine was read: a git URL or a local path, as the list names it
    commit: str  # the commit read
    engine_uuid: str
    engine_slug: str
    engine_name: str
    engine_purpose: str
    engine_version: str
    produced_result_kinds: tuple[str, ...]
    standards: tuple[ProvidedStandard, ...]
    tools: tuple[str, ...]
    bounds: tuple[Bound, ...] = ()  # what the engine will not do; none when its identity states none

    @property
    def scope(self) -> EngineScope:
        return EngineScope(self.engine_uuid, self.engine_slug, self.produced_result_kinds, self.bounds)


def _identity(text: str) -> dict[str, Any]:
    try:
        identity = load_yaml(text)
    except YAMLError as error:
        raise MalformedRecord(f"engine.yaml does not parse: {str(error).splitlines()[0]}") from error
    if not isinstance(identity, dict):
        raise MalformedRecord("engine.yaml is not a mapping")
    missing = [name for name in IDENTITY_FIELDS if not isinstance(identity.get(name), str) or not identity[name]]
    if missing:
        raise MalformedRecord(f"engine.yaml lacks {', '.join(missing)}")
    kinds = identity.get("produced_result_kinds") or []
    if not isinstance(kinds, list) or not all(isinstance(kind, str) for kind in kinds):
        raise MalformedRecord("engine.yaml: produced_result_kinds is a list of result kind slugs")
    return identity


def standard_of(text: str) -> ProvidedStandard | None:
    """A guideline's or a pattern's citation and title from its front matter; None for a file that is neither."""
    front_matter = split_front_matter(text).front_matter_text
    fields = parse_front_matter(front_matter).fields if front_matter is not None else None
    if not fields or not isinstance(fields.get("title"), str):
        return None
    for kind, slug_field in STANDARD_DIRECTORIES.values():
        if isinstance(fields.get(slug_field), str):
            return ProvidedStandard(f"{kind}:{fields[slug_field]}", fields["title"])
    return None


def is_standard_path(path: str, under: PurePosixPath = REPOSITORY_ROOT) -> bool:
    """Whether a path is a Markdown file directly in the guidelines or patterns directory below `under`."""
    candidate = PurePosixPath(path)
    return candidate.suffix == ".md" and candidate.parent.parent == under and candidate.parent.name in STANDARD_DIRECTORIES


def standards_in(texts: Mapping[str, str]) -> tuple[ProvidedStandard, ...]:
    return tuple(standard for _, text in sorted(texts.items()) if (standard := standard_of(text)) is not None)


def tools_of(pyproject_text: str) -> tuple[str, ...]:
    """The commands a `pyproject.toml` installs."""
    try:
        scripts = tomllib.loads(pyproject_text).get("project", {}).get("scripts", {})
    except tomllib.TOMLDecodeError as error:
        raise MalformedRecord(f"pyproject.toml does not parse: {error}") from error
    return tuple(sorted(str(name) for name in scripts)) if isinstance(scripts, dict) else ()


def engine_manifest(
    repository: str, commit: str, identity_text: str, standard_texts: Mapping[str, str], pyproject_texts: Mapping[str, str]
) -> EngineManifest:
    identity = _identity(identity_text)
    standards = standards_in(standard_texts)
    tools = sorted({tool for _, text in sorted(pyproject_texts.items()) for tool in tools_of(text)})
    return EngineManifest(
        repository=repository,
        commit=commit,
        engine_uuid=identity["engine_uuid"],
        engine_slug=identity["engine_slug"],
        engine_name=identity["engine_name"],
        engine_purpose=identity["engine_purpose"],
        engine_version=identity["engine_version"],
        produced_result_kinds=tuple(identity.get("produced_result_kinds") or ()),
        standards=standards,
        tools=tuple(tools),
        bounds=bounds_of(identity, "engine.yaml"),
    )


@dataclass(frozen=True)
class StandardModule:
    module_uuid: str
    module_slug: str
    module_name: str
    module_purpose: str
    standards: tuple[ProvidedStandard, ...]


@dataclass(frozen=True)
class StandardsRepository:
    repository: str  # where it was read: a git URL or a local path, as the list names it
    commit: str  # the commit read
    standard_modules: tuple[StandardModule, ...]


def is_standard_module_manifest(path: str) -> bool:
    candidate = PurePosixPath(path)
    return candidate.name == MANIFEST_FILE and candidate.parts[0] == STANDARD_MODULES_DIRECTORY


def _standard_module(path: str, text: str, standard_texts: Mapping[str, str]) -> StandardModule:
    try:
        raw = load_yaml(text)
    except YAMLError as error:
        raise MalformedRecord(f"{path} does not parse: {str(error).splitlines()[0]}") from error
    if not isinstance(raw, dict):
        raise MalformedRecord(f"{path} is not a mapping")
    missing = [name for name in STANDARD_MODULE_FIELDS if not isinstance(raw.get(name), str) or not raw[name]]
    if missing:
        raise MalformedRecord(f"{path} lacks {', '.join(missing)}")
    directory = PurePosixPath(path).parent
    held = {name: content for name, content in standard_texts.items() if is_standard_path(name, directory)}
    return StandardModule(raw["module_uuid"], raw["module_slug"], raw["module_name"], raw["module_purpose"], standards_in(held))


def standards_repository_manifest(
    repository: str, commit: str, manifest_texts: Mapping[str, str], standard_texts: Mapping[str, str]
) -> StandardsRepository:
    """Every standard module whose manifest sits below the standard modules directory, with the guidelines and patterns
    in its own directory."""
    modules = [_standard_module(path, text, standard_texts) for path, text in sorted(manifest_texts.items())]
    return StandardsRepository(repository, commit, tuple(sorted(modules, key=lambda module: module.module_slug)))
