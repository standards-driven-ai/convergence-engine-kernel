"""Members and grants as values, read from their front matter, and the shape rules of a grant's statements.

Pure: every function takes parsed fields and returns values or problems; nothing here reads a file.
"""

import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.record_kinds import SLUG_PATTERN, SLUG_WORD

WILDCARD = "*"
GRANT_CAPABILITY = "grant-capability"
BOOTSTRAP_BASIS = "bootstrap"
LEFT_STATUS = "left"
STATEMENT_KEYS = frozenset({"effect", "capabilities", "within", "conditions"})
CONDITION_KEYS = frozenset({"attribute", "operator", "values"})
# `within` keys, each narrowing where a statement holds; the keys on which a whole-value wildcard is allowed.
# `engine_uuids` matches the engine whose repository holds the record; `recorded_by_engine_uuids` the engine that recorded a
# Change, wherever it lives, and ["*"] there means "recorded by some engine", never a person's own Change.
WITHIN_KEYS = ("engine_uuids", "standard_module_uuids", "scope_kinds", "concerns", "result_kinds", "recorded_by_engine_uuids")
WILDCARD_KEYS = frozenset({"engine_uuids", "concerns", "result_kinds", "recorded_by_engine_uuids"})
UUID_KEYS = frozenset({"engine_uuids", "standard_module_uuids", "recorded_by_engine_uuids"})
# What a mark records about the record it signs, so the grant is checked against facts that never move.
COVERED_AS_KEYS = frozenset({"engine_uuid", "standard_module_uuid", "concerns", "result_kind", "module_slug", "recorded_by_engine_uuid"})
# A capability a standard module's kind is signed by, qualified by that module's slug: `{module_slug}/{capability}`. A grant
# may name one wherever it is held, selected there or not; it entitles only a mark on a kind that module declares.
QUALIFIED_CAPABILITY_SEPARATOR = "/"
_QUALIFIED_CAPABILITY = re.compile(rf"^{SLUG_WORD}{QUALIFIED_CAPABILITY_SEPARATOR}{SLUG_WORD}$")
_MODULE_SLUG = re.compile(rf"^{SLUG_WORD}$")


def qualified_capability(module_slug: str, capability: str) -> str:
    return f"{module_slug}{QUALIFIED_CAPABILITY_SEPARATOR}{capability}"


def is_qualified_capability(name: str) -> bool:
    """Whether a capability a grant names is qualified by a standard module's slug; whether that module declares it is
    checked when the grant is relied on, where the module is selected."""
    return bool(_QUALIFIED_CAPABILITY.match(name))


def _unqualified(name: str) -> str:
    return name.rsplit(QUALIFIED_CAPABILITY_SEPARATOR, 1)[-1]


def names_may_denote_one_capability(first: str, second: str) -> bool:
    """Whether two names a grant lists may stand for one capability: the same name, or a bare name and that capability qualified
    by any module's slug. Two qualified names stand for one only when they are the same, since each names its module."""
    if first == second:
        return True
    if is_qualified_capability(first) and is_qualified_capability(second):
        return False
    return _unqualified(first) == _unqualified(second)


def capability_names(capability: str, module_slug: str | None) -> tuple[str, ...]:
    """The names a grant statement may list to cover a mark made under `capability`: the capability itself, and, for a kind a
    standard module declares (`module_slug`, as the mark's coverage records it), the capability qualified by that module's slug."""
    if module_slug is None:
        return (capability,)
    return (capability, qualified_capability(module_slug, capability))


@dataclass(frozen=True)
class Within:
    """Where a statement holds. A key left out (None) holds everywhere in the grant's domain; an empty key is refused
    where the grant is written (GRANT_STATEMENTS), so a present key always narrows."""

    engine_uuids: tuple[str, ...] | None = None
    standard_module_uuids: tuple[str, ...] | None = None
    scope_kinds: tuple[str, ...] | None = None
    concerns: tuple[str, ...] | None = None
    result_kinds: tuple[str, ...] | None = None
    recorded_by_engine_uuids: tuple[str, ...] | None = None

    def values(self, key: str) -> tuple[str, ...] | None:
        found: tuple[str, ...] | None = getattr(self, key)
        return found


@dataclass(frozen=True)
class Statement:
    effect: str
    capabilities: tuple[str, ...]
    within: Within
    has_conditions: bool


@dataclass(frozen=True)
class Coverage:
    """The facts of a signed record a grant is checked against: its engine, the standard module its scope names (None for a
    repository-wide one), its concerns, its kind when the capability ratifies a result, and the slug of the selected standard module that
    declares its kind (None for a kind the kernel or the repository declares)."""

    engine_uuid: str | None
    standard_module_uuid: str | None
    concerns: tuple[str, ...]
    result_kind: str | None = None
    module_slug: str | None = None
    recorded_by_engine_uuid: str | None = None  # the engine that recorded a Change; None on a person's own

    def as_mapping(self) -> dict[str, Any]:
        mapping: dict[str, Any] = {}
        if self.engine_uuid is not None:
            mapping["engine_uuid"] = self.engine_uuid
        if self.standard_module_uuid is not None:
            mapping["standard_module_uuid"] = self.standard_module_uuid
        mapping["concerns"] = list(self.concerns)
        if self.result_kind is not None:
            mapping["result_kind"] = self.result_kind
        if self.module_slug is not None:
            mapping["module_slug"] = self.module_slug
        if self.recorded_by_engine_uuid is not None:
            mapping["recorded_by_engine_uuid"] = self.recorded_by_engine_uuid
        return mapping


# The coverage of a record that is not in an engine or a standard module and lists no concerns, such as a grant.
UNNARROWED_COVERAGE = Coverage(engine_uuid=None, standard_module_uuid=None, concerns=())


@dataclass(frozen=True)
class Mark:
    """The parts of a well-formed `ratified` mark the grant chain needs."""

    member_uuid: str
    capability: str
    grant_uuid: str | None
    grant_workspace_uuid: str | None
    ratified_on: datetime.date
    covered_as: Coverage | None


@dataclass(frozen=True)
class Grant:
    path: str
    grant_uuid: str
    slug: str
    title: str
    member_uuid: str
    basis: str
    starts_on: datetime.date
    expires_on: datetime.date | None
    statements: tuple[Statement, ...]
    mark: Mark | None
    ends: tuple[str, ...]  # the grants this one supersedes or retires


@dataclass(frozen=True)
class Member:
    path: str
    member_uuid: str
    slug: str
    status: str
    left_on: datetime.date | None


def _is_name_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item for item in value) and len(set(value)) == len(value)


def _within_problems(raw: Any, where: str, scope_kinds: frozenset[str]) -> list[str]:
    if not isinstance(raw, dict) or not set(raw) <= set(WITHIN_KEYS):
        return [f"{where}: within maps some of {', '.join(WITHIN_KEYS)} to lists"]
    if not raw:
        return [f"{where}: within narrows by at least one key; leave it out to hold everywhere in the grant's domain"]
    problems = []
    for key, values in raw.items():
        if not _is_name_list(values):
            problems.append(f"{where}: within.{key} is a list of distinct values")
            continue
        if not values:
            problems.append(f"{where}: within.{key} lists at least one value; leave the key out to hold everywhere in the grant's domain")
            continue
        if WILDCARD in values and (key not in WILDCARD_KEYS or len(values) > 1):
            problems.append(f'{where}: within.{key} may be ["*"] only on {", ".join(sorted(WILDCARD_KEYS))}, and alone')
            continue
        if key in UUID_KEYS and not all(value == WILDCARD or uuid_version(value) == 4 for value in values):
            problems.append(f"{where}: within.{key} lists lowercase version 4 UUIDs")
        if key == "scope_kinds" and not set(values) <= scope_kinds:
            problems.append(f"{where}: within.scope_kinds lists values of registry:scope-kinds ({', '.join(sorted(scope_kinds))})")
        if any(value != WILDCARD and "*" in value for value in values):
            problems.append(f"{where}: within.{key}: a wildcard stands for a whole value, never part of one")
    return problems


def _conditions_problems(raw: Any, where: str) -> list[str]:
    if not isinstance(raw, list) or not raw:
        return [f"{where}: conditions is a non-empty list, or left out"]
    for position, condition in enumerate(raw, start=1):
        if (
            not isinstance(condition, dict)
            or set(condition) != CONDITION_KEYS
            or not all(isinstance(condition[key], str) and condition[key] for key in ("attribute", "operator"))
            or not _is_name_list(condition["values"])
            or not condition["values"]
        ):
            return [f"{where}: condition {position} holds attribute, operator and a non-empty list of values"]
    return []


def statement_problems(raw: Any, capabilities: frozenset[str], effects: frozenset[str], scope_kinds: frozenset[str]) -> list[str]:
    """What is wrong with a grant's `statements`, each as a phrase (GRANT_STATEMENTS)."""
    if not isinstance(raw, list):
        return ["statements is a list of statements"]
    problems: list[str] = []
    for position, statement in enumerate(raw, start=1):
        where = f"statement {position}"
        if not isinstance(statement, dict) or not {"effect", "capabilities"} <= set(statement) <= STATEMENT_KEYS:
            problems.append(f"{where}: holds effect and capabilities, and optionally within and conditions")
            continue
        if statement["effect"] not in effects:
            problems.append(f"{where}: effect is one of registry:grant-effects ({', '.join(sorted(effects))})")
        named = statement["capabilities"]
        if not _is_name_list(named) or not named:
            problems.append(f"{where}: capabilities is a non-empty list of distinct capabilities")
        else:
            unknown = [name for name in named if name not in capabilities and not is_qualified_capability(name)]
            if unknown:
                problems.append(
                    f"{where}: capabilities neither in registry:capabilities, signing a selected standard module's kind, nor"
                    f" named as {{module_slug}}{QUALIFIED_CAPABILITY_SEPARATOR}{{capability}}: {', '.join(unknown)}"
                )
        if "within" in statement:
            problems.extend(_within_problems(statement["within"], where, scope_kinds))
        if "conditions" in statement:
            problems.extend(_conditions_problems(statement["conditions"], where))
    return problems


def parse_statements(raw: list[dict[str, Any]]) -> tuple[Statement, ...]:
    """Statements that `statement_problems` passed."""
    return tuple(
        Statement(
            effect=statement["effect"],
            capabilities=tuple(statement["capabilities"]),
            within=Within(**{key: tuple(values) for key, values in statement.get("within", {}).items()}),
            has_conditions="conditions" in statement,
        )
        for statement in raw
    )


def covered_as_problems(raw: Any) -> list[str]:
    """What is wrong with a mark's `covered_as`, each as a phrase."""
    if not isinstance(raw, dict) or "concerns" not in raw or not set(raw) <= COVERED_AS_KEYS:
        return [f"covered_as holds concerns, and optionally {', '.join(sorted(COVERED_AS_KEYS - {'concerns'}))}"]
    problems = []
    for key in ("engine_uuid", "standard_module_uuid", "recorded_by_engine_uuid"):
        if key in raw and uuid_version(raw[key]) != 4:
            problems.append(f"covered_as.{key} is a lowercase version 4 UUID")
    if not isinstance(raw["concerns"], list) or not all(isinstance(item, str) and SLUG_PATTERN.match(item) for item in raw["concerns"]):
        problems.append("covered_as.concerns lists the record's concerns, or is empty")
    if "result_kind" in raw and not (isinstance(raw["result_kind"], str) and raw["result_kind"]):
        problems.append("covered_as.result_kind names the result's kind")
    if "module_slug" in raw and not (isinstance(raw["module_slug"], str) and _MODULE_SLUG.match(raw["module_slug"])):
        problems.append("covered_as.module_slug names the standard module that declares the record's kind")
    return problems


def coverage_from_mapping(raw: Mapping[str, Any]) -> Coverage:
    """A coverage `covered_as_problems` passed."""
    return Coverage(
        engine_uuid=raw.get("engine_uuid"),
        standard_module_uuid=raw.get("standard_module_uuid"),
        concerns=tuple(raw["concerns"]),
        result_kind=raw.get("result_kind"),
        module_slug=raw.get("module_slug"),
        recorded_by_engine_uuid=raw.get("recorded_by_engine_uuid"),
    )


def mark_from_fields(raw: Mapping[str, Any], ratified_on: datetime.date) -> Mark:
    """The chain's view of a mark that `mark_problems` passed."""
    grant = raw.get("grant")
    covered_as = raw.get("covered_as")
    return Mark(
        member_uuid=raw["member_uuid"],
        capability=raw["capability"],
        grant_uuid=grant["record_uuid"] if isinstance(grant, dict) else None,
        grant_workspace_uuid=grant.get("workspace_uuid") if isinstance(grant, dict) else None,
        ratified_on=ratified_on,
        covered_as=coverage_from_mapping(covered_as) if isinstance(covered_as, dict) else None,
    )
