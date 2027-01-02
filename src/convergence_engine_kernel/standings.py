"""Computing the standing of sealed records from the records that relate to them.

A sealed record stores no status (decision:2026-11-26-status-fields-are-named-per-vocabulary). Its standing is
computed here, by one pure function every tool shares. The first rule that matches decides:

1. draft: no `ratified` mark, or not yet on the default branch;
2. retired: a record that has ever been in force lists it in `retires`;
3. superseded: a record that has ever been in force lists it in `supersedes`;
4. expired: `today` is past its `expires_on` (only when `today` is given; lint never gives it);
5. active: none of the above.

A record a draft lists in `supersedes` is noted as having a replacement pending, which changes no standing: an
Assumption's replacement is not in force until its owner accepts it.

A record has ever been in force when it is marked and on the default branch; marks on sealed records are never
removed, so ending a successor never revives the record it replaced.

A living document stores where it stands once in force: active, superseded or retired. Whether an active one is in force
yet is computed, by `living_standing`, from the marks of the Decisions that back it, and part by part, by
`part_standings`, for a part whose own Decisions are named in `backs_section`
(decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it).
"""

import datetime
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum


class Standing(StrEnum):
    DRAFT = "draft"
    RETIRED = "retired"
    SUPERSEDED = "superseded"
    EXPIRED = "expired"
    ACTIVE = "active"


ENDED_STANDINGS = frozenset({Standing.RETIRED, Standing.SUPERSEDED, Standing.EXPIRED})


class SourceStanding(StrEnum):
    """How far a source may be relied on, computed as a sealed record's standing is and named for what a source is
    (`registry:source-standings`): a source is never signed, so it is in force once it reaches the default branch."""

    CURRENT = "current"
    SUPERSEDED = "superseded"
    DISCARDED = "discarded"


_SOURCE_STANDING_OF = {
    Standing.DRAFT: SourceStanding.CURRENT,  # not yet merged: nothing has ended it, and lint treats it as merged
    Standing.ACTIVE: SourceStanding.CURRENT,
    Standing.EXPIRED: SourceStanding.CURRENT,  # a source states no expiry; kept so every standing maps
    Standing.SUPERSEDED: SourceStanding.SUPERSEDED,
    Standing.RETIRED: SourceStanding.DISCARDED,
}


def source_standing(standing: Standing) -> SourceStanding:
    """A source's standing from its computed one: superseded when a later source in force supersedes it, discarded when a
    record in force retires it, else current."""
    return _SOURCE_STANDING_OF[standing]


def living_standing(stored: str, backing_decisions_ratified: Sequence[bool]) -> str:
    """Where a living document stands: draft while it is stored active and none of the Decisions backing it is ratified,
    else what it stores. One backed by no Decision found keeps what it stores (STANDARD_BACKED asks for one)."""
    if stored != Standing.ACTIVE or not backing_decisions_ratified or any(backing_decisions_ratified):
        return stored
    return Standing.DRAFT


def part_standings(stored: str, backing_by_part: Mapping[str, Sequence[bool]]) -> dict[str, str]:
    """Where each part of a living standard stands that names its own backing Decisions (`backs_section`): in force once
    one of them is ratified, draft until then. A part naming none, and every heading under a named part, takes the
    standing of the part above it, and at the top the standard's own (`living_standing`)."""
    return {part: living_standing(stored, ratified) for part, ratified in backing_by_part.items()}


@dataclass(frozen=True)
class Relationships:
    """The UUIDs of the earlier records a sealed record relates to, by relationship."""

    supersedes: tuple[str, ...] = ()
    revises: tuple[str, ...] = ()
    extends: tuple[str, ...] = ()
    retires: tuple[str, ...] = ()
    carries_forward: tuple[str, ...] = ()

    def targets(self) -> tuple[str, ...]:
        return self.supersedes + self.revises + self.extends + self.retires + self.carries_forward


@dataclass(frozen=True)
class SealedRecord:
    document_uuid: str
    ratified: bool
    relationships: Relationships = field(default_factory=Relationships)
    on_default_branch: bool = True
    expires_on: datetime.date | None = None

    @property
    def has_been_in_force(self) -> bool:
        return self.ratified and self.on_default_branch


@dataclass(frozen=True)
class StandingReport:
    """A record's standing, and the notes shown beside it."""

    standing: Standing
    ended_by: tuple[str, ...] = ()
    revised_by: tuple[str, ...] = ()
    extended_by: tuple[str, ...] = ()
    chain_head: str | None = None
    target_superseded: bool = False
    carried_forward_by: str | None = None
    replacements_pending: tuple[str, ...] = ()  # records listing it in `supersedes` that have not been in force


def _pending_listers(documents: Iterable[SealedRecord], field: str) -> dict[str, list[str]]:
    """For each target UUID, the records that list it under `field` and have not been in force, in UUID order."""
    found: dict[str, list[str]] = defaultdict(list)
    for document in documents:
        if not document.has_been_in_force:
            for target in getattr(document.relationships, field):
                found[target].append(document.document_uuid)
    return {target: sorted(listers) for target, listers in found.items()}


def _listers(documents: Iterable[SealedRecord], field: str) -> dict[str, list[str]]:
    """For each target UUID, the records that have been in force and list it under `field`, in UUID order."""
    found: dict[str, list[str]] = defaultdict(list)
    for document in documents:
        if document.has_been_in_force:
            for target in getattr(document.relationships, field):
                found[target].append(document.document_uuid)
    return {target: sorted(listers) for target, listers in found.items()}


def _chain_head(document_uuid: str, superseded_by: Mapping[str, list[str]]) -> str:
    """The latest record in the supersession chain that starts here; a cycle stops at the record seen twice."""
    seen = {document_uuid}
    current = document_uuid
    while superseded_by.get(current):
        successor = superseded_by[current][0]
        if successor in seen:
            break
        seen.add(successor)
        current = successor
    return current


def _standing_of(document: SealedRecord, retired_by: list[str], superseded_by: list[str], today: datetime.date | None) -> Standing:
    if not document.has_been_in_force:
        return Standing.DRAFT
    if retired_by:
        return Standing.RETIRED
    if superseded_by:
        return Standing.SUPERSEDED
    if today is not None and document.expires_on is not None and today > document.expires_on:
        return Standing.EXPIRED
    return Standing.ACTIVE


def compute_standings(documents: Iterable[SealedRecord], today: datetime.date | None = None) -> dict[str, StandingReport]:
    """Every record's standing and notes, keyed by UUID. Pass `today` only when a query asks for expiry."""
    documents = list(documents)
    retired_by = _listers(documents, "retires")
    superseded_by = _listers(documents, "supersedes")
    revised_by = _listers(documents, "revises")
    extended_by = _listers(documents, "extends")
    carried_by = _listers(documents, "carries_forward")
    pending = _pending_listers(documents, "supersedes")

    standings = {
        document.document_uuid: _standing_of(
            document, retired_by.get(document.document_uuid, []), superseded_by.get(document.document_uuid, []), today
        )
        for document in documents
    }
    reports: dict[str, StandingReport] = {}
    for document in documents:
        own = document.document_uuid
        targets = document.relationships.revises + document.relationships.extends
        carried = carried_by.get(own, [])
        reports[own] = StandingReport(
            standing=standings[own],
            ended_by=tuple(retired_by.get(own, []) + superseded_by.get(own, [])),
            revised_by=tuple(revised_by.get(own, [])),
            extended_by=tuple(extended_by.get(own, [])),
            chain_head=_chain_head(own, superseded_by) if own in superseded_by else None,
            target_superseded=not carried and any(standings.get(target) is Standing.SUPERSEDED for target in targets),
            carried_forward_by=carried[0] if carried else None,
            replacements_pending=tuple(pending.get(own, [])),
        )
    return reports
