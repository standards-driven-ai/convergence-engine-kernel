"""An engine's bounds, the optional `bounds` field of its identity file: what the engine will not do, each a short statement
under a stable slug, so a misroute can name the bound it crossed. And the overlap check over a published list's engines.

Pure. Why: `decision:2026-12-09-the-engine-manifest-states-its-bounds`, which revises
`decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` § Consequences.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.record_kinds import SLUG_PATTERN

BOUNDS_FIELD = "bounds"
_BOUND_KEYS = frozenset({"bound_slug", "statement"})


def _is_one_line(value: Any) -> bool:
    return isinstance(value, str) and value.strip() != "" and "\n" not in value.strip()


@dataclass(frozen=True, slots=True)
class Bound:
    bound_slug: str  # stable: a misroute names the bound it crossed by this slug
    statement: str  # one line: what the engine will not do


@dataclass(frozen=True, slots=True)
class EngineScope:
    """What one engine rules and what it will not do, as its manifest states them."""

    engine_uuid: str
    engine_slug: str
    produced_result_kinds: tuple[str, ...]
    bounds: tuple[Bound, ...]


@dataclass(frozen=True, slots=True)
class ResultKindOverlap:
    """A result kind that more than one engine of the same list produces."""

    result_kind: str
    engine_slugs: tuple[str, ...]

    def describe(self) -> str:
        return f"result kind `{self.result_kind}` is produced by more than one engine: {', '.join(self.engine_slugs)}"


def bounds_problems(raw: Any) -> list[str]:
    """Every problem with the value of `bounds`: a non-empty list of `{bound_slug, statement}`, each slug once."""
    if not isinstance(raw, list) or not raw:
        return [f"{BOUNDS_FIELD} is a non-empty list of {{bound_slug, statement}}; leave it out when the engine states none"]
    problems = []
    for position, entry in enumerate(raw, start=1):
        where = f"{BOUNDS_FIELD} entry {position}"
        if not isinstance(entry, dict) or set(entry) != _BOUND_KEYS:
            problems.append(f"{where} holds exactly bound_slug and statement")
            continue
        if not isinstance(entry["bound_slug"], str) or not SLUG_PATTERN.match(entry["bound_slug"]):
            problems.append(f"{where}: bound_slug is lowercase words joined by hyphens")
        if not _is_one_line(entry["statement"]):
            problems.append(f"{where}: statement is one line of text")
    slugs = [entry["bound_slug"] for entry in raw if isinstance(entry, dict) and isinstance(entry.get("bound_slug"), str)]
    if len(set(slugs)) != len(slugs):
        problems.append(f"{BOUNDS_FIELD} names each bound_slug once")
    return problems


def parse_bounds(raw: Any, label: str) -> tuple[Bound, ...]:
    """The bounds a manifest or catalog states, when it holds the field; MalformedRecord naming every problem."""
    problems = bounds_problems(raw)
    if problems:
        raise MalformedRecord(f"{label}: " + "; ".join(problems))
    return tuple(Bound(entry["bound_slug"], entry["statement"]) for entry in raw)


def bounds_of(fields: Mapping[str, Any], label: str) -> tuple[Bound, ...]:
    """The bounds a mapping states under `bounds`; none when it leaves the field out."""
    return parse_bounds(fields[BOUNDS_FIELD], label) if BOUNDS_FIELD in fields else ()


def bounds_mapping(bounds: Iterable[Bound]) -> list[dict[str, str]]:
    return [{"bound_slug": bound.bound_slug, "statement": bound.statement} for bound in bounds]


def result_kind_overlaps(scopes: Iterable[EngineScope]) -> list[ResultKindOverlap]:
    """Each result kind more than one of these engines produces (engines told apart by engine_uuid, so an engine listed
    twice never overlaps itself), with the engines' slugs, by result kind then slug."""
    producers: dict[str, dict[str, str]] = {}
    for scope in scopes:
        for kind in scope.produced_result_kinds:
            producers.setdefault(kind, {})[scope.engine_uuid] = scope.engine_slug
    return [ResultKindOverlap(kind, tuple(sorted(engines.values()))) for kind, engines in sorted(producers.items()) if len(engines) > 1]
