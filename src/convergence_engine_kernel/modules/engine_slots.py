"""An engine's slots and its default standards: `standards_slots` in `engine.yaml`.

Pure. A slot is a job a standard does for the engine (`function-decomposition`, say); a standard module says which slots it
fills (`fills_slots`). An engine marks the slots it cannot work without as `required`, and may name a default standard module
for a slot, pinned exactly, or a default bundle for all of them (`standards_default_bundle`). The engine never loads
its defaults for itself: `engine-module defaults` adds them to a workspace's selection, at its root or in a project,
only where nothing selected there already fills the slot, so the workspace's own choice always wins.
"""

from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.document_kinds import SLUG_PATTERN
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.modules.manifest import MODULE_UUID_VERSION
from convergence_engine_kernel.modules.selection import is_allowed_url, is_module_rev, is_rev

STANDARDS_SLOTS_FIELD = "standards_slots"
STANDARDS_DEFAULT_BUNDLE_FIELD = "standards_default_bundle"
_SLOT_KEYS = frozenset({"slot_slug", "required", "default_module"})
_BUNDLE_KEYS = frozenset({"bundle_slug", "bundle_uuid", "source_slug", "url", "rev"})
_DEFAULT_KEYS = frozenset({"module_slug", "module_uuid", "source_slug", "url", "rev"})


@dataclass(frozen=True)
class DefaultModule:
    module_slug: str
    module_uuid: str
    source_slug: str
    url: str
    rev: str


@dataclass(frozen=True)
class DefaultBundle:
    bundle_slug: str
    bundle_uuid: str
    source_slug: str
    url: str
    rev: str


@dataclass(frozen=True)
class EngineSlot:
    slot_slug: str
    default_module: DefaultModule | None  # None: the engine names no default; the workspace selects one or none
    required: bool = False  # the engine cannot work where nothing fills it


def _is_slug(value: Any) -> bool:
    return isinstance(value, str) and bool(SLUG_PATTERN.match(value))


def _default_problems(value: Any, where: str) -> list[str]:
    if not isinstance(value, dict) or set(value) != _DEFAULT_KEYS:
        return [f"{where}.default_module holds exactly {', '.join(sorted(_DEFAULT_KEYS))}"]
    checks = (
        (_is_slug(value["module_slug"]), "module_slug is lowercase words joined by hyphens"),
        (uuid_version(value["module_uuid"]) == MODULE_UUID_VERSION, f"module_uuid is a version {MODULE_UUID_VERSION} UUID"),
        (_is_slug(value["source_slug"]), "source_slug is lowercase words joined by hyphens"),
        (is_allowed_url(value["url"]), "url is an https://, ssh://, user@host:path or file:/// git URL"),
        (
            is_module_rev(str(value["module_slug"]), value["rev"]),
            "rev is a full commit or the standard module's own release tag, {module_slug}-vMAJOR.MINOR.PATCH",
        ),
    )
    return [f"{where}.default_module: {message}" for passes, message in checks if not passes]


def standards_slot_problems(raw: Any) -> list[str]:
    """Every problem with the value of `standards_slots`."""
    if not isinstance(raw, list) or not raw:
        return [f"{STANDARDS_SLOTS_FIELD} is a non-empty list of {{slot_slug, required, default_module}}, the last two optional"]
    problems = []
    for position, entry in enumerate(raw, start=1):
        where = f"{STANDARDS_SLOTS_FIELD} entry {position}"
        if not isinstance(entry, dict) or "slot_slug" not in entry or not set(entry) <= _SLOT_KEYS:
            problems.append(f"{where} holds slot_slug and, optionally, required and default_module")
            continue
        if "required" in entry and entry["required"] is not True:
            problems.append(f"{where}: required is true when present; leave it out for a slot that is not required")
        if not _is_slug(entry["slot_slug"]):
            problems.append(f"{where}: slot_slug is lowercase words joined by hyphens")
        if "default_module" in entry:
            problems.extend(_default_problems(entry["default_module"], where))
    slugs = [entry.get("slot_slug") for entry in raw if isinstance(entry, dict)]
    if len(set(slugs)) != len(slugs):
        problems.append(f"{STANDARDS_SLOTS_FIELD} names each slot once")
    return problems


def default_bundle_problems(raw: Any) -> list[str]:
    """Every problem with the value of `standards_default_bundle`."""
    where = STANDARDS_DEFAULT_BUNDLE_FIELD
    if not isinstance(raw, dict) or set(raw) != _BUNDLE_KEYS:
        return [f"{where} holds exactly {', '.join(sorted(_BUNDLE_KEYS))}"]
    checks = (
        (_is_slug(raw["bundle_slug"]), "bundle_slug is lowercase words joined by hyphens"),
        (uuid_version(raw["bundle_uuid"]) == MODULE_UUID_VERSION, f"bundle_uuid is a version {MODULE_UUID_VERSION} UUID"),
        (_is_slug(raw["source_slug"]), "source_slug is lowercase words joined by hyphens"),
        (is_allowed_url(raw["url"]), "url is an https://, ssh://, user@host:path or file:/// git URL"),
        (is_rev(raw["rev"]), "rev is a tag or a full commit"),
    )
    return [f"{where}: {message}" for passes, message in checks if not passes]


def parse_standards_slots(raw: Any, label: str) -> tuple[EngineSlot, ...]:
    problems = standards_slot_problems(raw)
    if problems:
        raise MalformedDocument(f"{label}: " + "; ".join(problems))
    return tuple(
        EngineSlot(
            entry["slot_slug"],
            DefaultModule(**entry["default_module"]) if "default_module" in entry else None,
            entry.get("required", False),
        )
        for entry in raw
    )


def parse_default_bundle(raw: Any, label: str) -> DefaultBundle:
    problems = default_bundle_problems(raw)
    if problems:
        raise MalformedDocument(f"{label}: " + "; ".join(problems))
    return DefaultBundle(**raw)
