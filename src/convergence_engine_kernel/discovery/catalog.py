"""The two files of cross-engine discovery, as data: a publisher's list of engines and standards repositories, and the
catalog generated from it.

Pure. A catalog comes from another party, so it is parsed strictly: every field is checked, and anything else is an
error naming what is wrong, never a guess.
"""

import datetime
import re
from dataclasses import dataclass
from typing import Any

import yaml

from convergence_engine_kernel.discovery.manifest import EngineManifest, ProvidedStandard, StandardModule, StandardsRepository
from convergence_engine_kernel.engine_bounds import BOUNDS_FIELD, bounds_mapping, bounds_of
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

CATALOG_VERSION = 1
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_LIST_KEYS = frozenset({"list_name", "engines"})
_LIST_ENTRY_KEYS = frozenset({"repository", "ref"})
_CATALOG_KEYS = frozenset({"catalog_version", "list_name", "generated_at", "engines", "unreadable", "standards_repositories"})
_STANDARDS_REPOSITORY_KEYS = frozenset({"repository", "commit", "standard_modules"})
_STANDARD_MODULE_KEYS = frozenset({"module_uuid", "module_slug", "module_name", "module_purpose", "standards"})
_ENGINE_REQUIRED_KEYS = frozenset(
    {
        "repository",
        "commit",
        "engine_uuid",
        "engine_slug",
        "engine_name",
        "engine_purpose",
        "engine_version",
        "produced_result_kinds",
        "standards",
        "tools",
    }
)
# Written only for an engine that states bounds, so a catalog of engines stating none reads as before.
_ENGINE_KEYS = _ENGINE_REQUIRED_KEYS | {BOUNDS_FIELD}


@dataclass(frozen=True)
class ListedEngine:
    repository: str  # a git URL (https or ssh) or a local path
    ref: str | None  # a branch or tag; None for the repository's default branch


@dataclass(frozen=True)
class EngineList:
    list_name: str
    engines: tuple[ListedEngine, ...]


@dataclass(frozen=True)
class Unreadable:
    repository: str
    reason: str


@dataclass(frozen=True)
class Catalog:
    list_name: str
    generated_at: datetime.datetime  # UTC
    engines: tuple[EngineManifest, ...]
    unreadable: tuple[Unreadable, ...] = ()
    standards_repositories: tuple[StandardsRepository, ...] = ()


def _load(text: str, label: str) -> Any:
    try:
        return load_yaml(text)
    except YAMLError as error:
        raise MalformedRecord(f"{label} does not parse: {str(error).splitlines()[0]}") from error


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\n" in value:
        raise MalformedRecord(f"{label} is one line of text")
    return value


def parse_engine_list(text: str, label: str) -> EngineList:
    raw = _load(text, label)
    if not isinstance(raw, dict) or set(raw) != _LIST_KEYS:
        raise MalformedRecord(f"{label} holds exactly {', '.join(sorted(_LIST_KEYS))}")
    if not isinstance(raw["engines"], list) or not raw["engines"]:
        raise MalformedRecord(f"{label}: engines lists at least one engine")
    engines = []
    for position, entry in enumerate(raw["engines"], start=1):
        if not isinstance(entry, dict) or "repository" not in entry or not set(entry) <= _LIST_ENTRY_KEYS:
            raise MalformedRecord(f"{label}: engines entry {position} holds repository and, optionally, ref")
        ref = entry.get("ref")
        engines.append(ListedEngine(_text(entry["repository"], f"{label}: engines entry {position} repository"), ref and str(ref)))
    repositories = [engine.repository for engine in engines]
    if len(set(repositories)) != len(repositories):
        raise MalformedRecord(f"{label} names a repository twice")
    return EngineList(_text(raw["list_name"], f"{label}: list_name"), tuple(engines))


def _engine_mapping(engine: EngineManifest) -> dict[str, Any]:
    mapping: dict[str, Any] = {
        "repository": engine.repository,
        "commit": engine.commit,
        "engine_uuid": engine.engine_uuid,
        "engine_slug": engine.engine_slug,
        "engine_name": engine.engine_name,
        "engine_purpose": engine.engine_purpose,
        "engine_version": engine.engine_version,
        "produced_result_kinds": list(engine.produced_result_kinds),
        "standards": _standards_mapping(engine.standards),
        "tools": list(engine.tools),
    }
    if engine.bounds:
        mapping[BOUNDS_FIELD] = bounds_mapping(engine.bounds)
    return mapping


def _standards_mapping(standards: tuple[ProvidedStandard, ...]) -> list[dict[str, str]]:
    return [{"cited_as": standard.cited_as, "title": standard.title} for standard in standards]


def _standards_repository_mapping(repository: StandardsRepository) -> dict[str, Any]:
    return {
        "repository": repository.repository,
        "commit": repository.commit,
        "standard_modules": [
            {
                "module_uuid": module.module_uuid,
                "module_slug": module.module_slug,
                "module_name": module.module_name,
                "module_purpose": module.module_purpose,
                "standards": _standards_mapping(module.standards),
            }
            for module in repository.standard_modules
        ],
    }


CATALOG_HEADER = (
    "# A cross-engine catalog, generated by `engine-catalog generate`; never edit it by hand. Each engine's entry is\n"
    "# copied from that engine's own files at the commit named.\n"
)


def render_catalog(catalog: Catalog) -> str:
    record: dict[str, Any] = {
        "catalog_version": CATALOG_VERSION,
        "list_name": catalog.list_name,
        "generated_at": catalog.generated_at.astimezone(datetime.UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "engines": [_engine_mapping(engine) for engine in sorted(catalog.engines, key=lambda engine: engine.engine_slug)],
    }
    if catalog.standards_repositories:
        ordered = sorted(catalog.standards_repositories, key=lambda repository: repository.repository)
        record["standards_repositories"] = [_standards_repository_mapping(repository) for repository in ordered]
    if catalog.unreadable:
        record["unreadable"] = [{"repository": item.repository, "reason": item.reason} for item in catalog.unreadable]
    return CATALOG_HEADER + yaml.safe_dump(record, sort_keys=False, allow_unicode=True)


def _string_list(value: Any, label: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise MalformedRecord(f"{label} is a list of strings")
    return tuple(value)


def _standards(value: Any, label: str) -> tuple[ProvidedStandard, ...]:
    if not isinstance(value, list):
        raise MalformedRecord(f"{label} is a list")
    standards = []
    for entry in value:
        if not isinstance(entry, dict) or set(entry) != {"cited_as", "title"}:
            raise MalformedRecord(f"{label} entries hold exactly cited_as and title")
        standards.append(ProvidedStandard(_text(entry["cited_as"], f"{label} cited_as"), _text(entry["title"], f"{label} title")))
    return tuple(standards)


def _engine(raw: Any, label: str) -> EngineManifest:
    if not isinstance(raw, dict) or not _ENGINE_REQUIRED_KEYS <= set(raw) <= _ENGINE_KEYS:
        raise MalformedRecord(f"{label} holds exactly {', '.join(sorted(_ENGINE_REQUIRED_KEYS))}, and {BOUNDS_FIELD} optionally")
    if not isinstance(raw["engine_uuid"], str) or not _UUID.match(raw["engine_uuid"]):
        raise MalformedRecord(f"{label}: engine_uuid is a lowercase UUID")
    if not isinstance(raw["engine_slug"], str) or not _SLUG.match(raw["engine_slug"]):
        raise MalformedRecord(f"{label}: engine_slug is lowercase words joined by hyphens")
    _commit(raw["commit"], label)
    return EngineManifest(
        repository=_text(raw["repository"], f"{label}: repository"),
        commit=raw["commit"],
        engine_uuid=raw["engine_uuid"],
        engine_slug=raw["engine_slug"],
        engine_name=_text(raw["engine_name"], f"{label}: engine_name"),
        engine_purpose=_text(raw["engine_purpose"], f"{label}: engine_purpose"),
        engine_version=_text(raw["engine_version"], f"{label}: engine_version"),
        produced_result_kinds=_string_list(raw["produced_result_kinds"], f"{label}: produced_result_kinds"),
        standards=_standards(raw["standards"], f"{label}: standards"),
        tools=_string_list(raw["tools"], f"{label}: tools"),
        bounds=bounds_of(raw, label),
    )


def _commit(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _COMMIT.match(value):
        raise MalformedRecord(f"{label}: commit is a full commit hash")
    return value


def _standard_module(raw: Any, label: str) -> StandardModule:
    if not isinstance(raw, dict) or set(raw) != _STANDARD_MODULE_KEYS:
        raise MalformedRecord(f"{label} holds exactly {', '.join(sorted(_STANDARD_MODULE_KEYS))}")
    if not isinstance(raw["module_uuid"], str) or not _UUID.match(raw["module_uuid"]):
        raise MalformedRecord(f"{label}: module_uuid is a lowercase UUID")
    if not isinstance(raw["module_slug"], str) or not _SLUG.match(raw["module_slug"]):
        raise MalformedRecord(f"{label}: module_slug is lowercase words joined by hyphens")
    return StandardModule(
        module_uuid=raw["module_uuid"],
        module_slug=raw["module_slug"],
        module_name=_text(raw["module_name"], f"{label}: module_name"),
        module_purpose=_text(raw["module_purpose"], f"{label}: module_purpose"),
        standards=_standards(raw["standards"], f"{label}: standards"),
    )


def _standards_repository(raw: Any, label: str) -> StandardsRepository:
    if not isinstance(raw, dict) or set(raw) != _STANDARDS_REPOSITORY_KEYS:
        raise MalformedRecord(f"{label} holds exactly {', '.join(sorted(_STANDARDS_REPOSITORY_KEYS))}")
    if not isinstance(raw["standard_modules"], list):
        raise MalformedRecord(f"{label}: standard_modules is a list")
    modules = tuple(
        _standard_module(entry, f"{label}: standard_modules entry {position}")
        for position, entry in enumerate(raw["standard_modules"], start=1)
    )
    uuids = [module.module_uuid for module in modules]
    if len(set(uuids)) != len(uuids):
        raise MalformedRecord(f"{label} lists a module_uuid twice")
    return StandardsRepository(_text(raw["repository"], f"{label}: repository"), _commit(raw["commit"], label), modules)


def _generated_at(value: Any, label: str) -> datetime.datetime:
    moment = value if isinstance(value, datetime.datetime) else None
    if moment is None and isinstance(value, str):
        try:
            moment = datetime.datetime.fromisoformat(value)
        except ValueError:
            moment = None
    if moment is None or moment.tzinfo is None:
        raise MalformedRecord(f"{label}: generated_at is a time with its UTC offset")
    return moment.astimezone(datetime.UTC)


def parse_catalog(text: str, label: str) -> Catalog:
    raw = _load(text, label)
    if not isinstance(raw, dict) or not {"catalog_version", "list_name", "generated_at", "engines"} <= set(raw) <= _CATALOG_KEYS:
        raise MalformedRecord(
            f"{label} is not a catalog: it holds {', '.join(sorted(_CATALOG_KEYS))}, standards_repositories and unreadable optional"
        )
    if raw["catalog_version"] != CATALOG_VERSION:
        raise MalformedRecord(f"{label}: catalog_version {raw['catalog_version']!r} is not one this kernel reads ({CATALOG_VERSION})")
    if not isinstance(raw["engines"], list):
        raise MalformedRecord(f"{label}: engines is a list")
    engines = tuple(_engine(entry, f"{label}: engines entry {position}") for position, entry in enumerate(raw["engines"], start=1))
    uuids = [engine.engine_uuid for engine in engines]
    if len(set(uuids)) != len(uuids):
        raise MalformedRecord(f"{label} lists an engine_uuid twice")
    unreadable_raw = raw.get("unreadable", [])
    if not isinstance(unreadable_raw, list) or not all(
        isinstance(item, dict) and set(item) == {"repository", "reason"} for item in unreadable_raw
    ):
        raise MalformedRecord(f"{label}: unreadable entries hold exactly repository and reason")
    unreadable = tuple(Unreadable(str(item["repository"]), str(item["reason"])) for item in unreadable_raw)
    repositories_raw = raw.get("standards_repositories", [])
    if not isinstance(repositories_raw, list):
        raise MalformedRecord(f"{label}: standards_repositories is a list")
    repositories = tuple(
        _standards_repository(entry, f"{label}: standards_repositories entry {position}")
        for position, entry in enumerate(repositories_raw, start=1)
    )
    if len({repository.repository for repository in repositories}) != len(repositories):
        raise MalformedRecord(f"{label} lists a standards repository twice")
    list_name = _text(raw["list_name"], f"{label}: list_name")
    return Catalog(list_name, _generated_at(raw["generated_at"], label), engines, unreadable, repositories)


def is_stale(generated_at: datetime.datetime, now: datetime.datetime, stale_after: datetime.timedelta) -> bool:
    return now - generated_at > stale_after
