"""A use case as parsed from its file, and what a check reports."""

from dataclasses import dataclass

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.vocabulary import (
    ALTERNATIVE_FLOWS,
    ERROR_FLOWS,
    FLOW_PARTS,
    MAIN_FLOW,
    PART_ORDER,
    TRIGGERS,
)

SourceTags = tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Finding:
    check: CheckCode
    at: str
    reason: str


@dataclass(frozen=True, slots=True)
class Field:
    """One `- **Label:** value` line of an entry; a line with no value is not a field."""

    label: str
    value: str


@dataclass(frozen=True, slots=True)
class Step:
    number: int
    text: str
    source_tags: SourceTags | None


@dataclass(frozen=True, slots=True)
class Bullet:
    text: str
    identifier: str | None
    source_tags: SourceTags | None


@dataclass(frozen=True, slots=True)
class Entry:
    """One `###` subsection: a flow, criterion, constraint, deferral or question."""

    heading: str
    identifier: str | None
    fields: tuple[Field, ...]
    steps: tuple[Step, ...]

    @property
    def name(self) -> str:
        return self.identifier or f"### {self.heading}"

    @property
    def short_name(self) -> str:
        return self.heading.split(" ", 1)[1] if " " in self.heading else ""

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(field.label for field in self.fields)

    def values_of(self, label: str) -> tuple[str, ...]:
        return tuple(field.value for field in self.fields if field.label == label)


@dataclass(frozen=True, slots=True)
class Part:
    name: str
    holds_none: bool
    is_empty: bool
    closing_tags: SourceTags | None
    bullets: tuple[Bullet, ...]
    steps: tuple[Step, ...]
    entries: tuple[Entry, ...]
    unformed_lines: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Header:
    use_case_uuid: str | None
    use_case_slug: str | None
    is_confirmed: bool
    superseded_uuids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class UseCase:
    header: Header
    section_names: tuple[str, ...]
    parts: tuple[Part, ...]

    def part(self, name: str) -> Part | None:
        return next((part for part in self.parts if part.name == name), None)

    def entries(self, *part_names: str) -> tuple[Entry, ...]:
        return tuple(entry for name in part_names if (part := self.part(name)) for entry in part.entries)

    @property
    def flows(self) -> tuple[Entry, ...]:
        return self.entries(*FLOW_PARTS)

    @property
    def main_steps(self) -> tuple[Step, ...]:
        main_flow = self.part(MAIN_FLOW)
        return main_flow.steps if main_flow else ()

    def citeable_identifiers(self) -> frozenset[str]:
        """Every identifier another part may name (definition.md § Identifiers and Citing a Part), sources aside."""
        triggers = self.part(TRIGGERS)
        trigger_identifiers = {bullet.identifier for bullet in triggers.bullets if bullet.identifier} if triggers else set()
        main_steps = {f"step {step.number}" for step in self.main_steps}
        entry_identifiers = {
            entry.identifier for name in PART_ORDER if (part := self.part(name)) for entry in part.entries if entry.identifier
        }
        flow_steps = {
            f"{flow.identifier} step {step.number}"
            for flow in self.entries(ALTERNATIVE_FLOWS, ERROR_FLOWS)
            if flow.identifier
            for step in flow.steps
        }
        return frozenset(trigger_identifiers | main_steps | entry_identifiers | flow_steps)


@dataclass(frozen=True, slots=True)
class SupersessionChain:
    """The versions a use case supersedes, newest first, and the UUID the chain could not follow, if any."""

    earlier_versions: tuple[UseCase, ...]
    unresolved_uuid: str | None
