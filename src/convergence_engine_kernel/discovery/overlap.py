"""The overlap check over a published list's engines: two engines that produce the same result kind overlap.

Pure. Why: `decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards`, whose bounds are typed facts,
the result kinds an engine produces among them.
"""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EngineScope:
    """The result kinds one engine produces, as its manifest states them."""

    engine_uuid: str
    engine_slug: str
    produced_result_kinds: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ResultKindOverlap:
    """A result kind that more than one engine of the same list produces."""

    result_kind: str
    engine_slugs: tuple[str, ...]

    def describe(self) -> str:
        return f"result kind `{self.result_kind}` is produced by more than one engine: {', '.join(self.engine_slugs)}"


def result_kind_overlaps(scopes: Iterable[EngineScope]) -> list[ResultKindOverlap]:
    """Each result kind more than one of these engines produces (engines told apart by engine_uuid, so an engine listed
    twice never overlaps itself), with the engines' slugs, by result kind then slug."""
    producers: dict[str, dict[str, str]] = {}
    for scope in scopes:
        for kind in scope.produced_result_kinds:
            producers.setdefault(kind, {})[scope.engine_uuid] = scope.engine_slug
    return [ResultKindOverlap(kind, tuple(sorted(engines.values()))) for kind, engines in sorted(producers.items()) if len(engines) > 1]
