"""The checks of the Assumptions lock (decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked). Pure.

Over the documents as they stand (engine-lint):
- ASSUMPTION_OWNER_MATCH: where an Assumption names its owner, the mark accepting it is that owner's.
- ASSUMPTION_SUPERSEDED_ACCEPTED: an Assumption that replaces an accepted one is accepted itself, unless the danger
  setting for accepted Assumptions is on for the replaced one's files.

Over a range, an Assumption at its base being live (engine-lint commits):
- ASSUMPTION_LIVE_KEPT: a live Assumption is never deleted.
- ASSUMPTION_OVERTURN_ASKED: a live Assumption the range replaces (an added Assumption lists it in `supersedes`) or alters
  (a Change opened in the range covers it as `altered`) carries its owner's agreement in `overturned`, or was told under
  one of: the danger setting for it, accepted or not; the owner's "don't ask me about this one again", on an ask citing
  it or an Assumption it replaced; or, for one nobody accepted, `advanced.assumptions.settled_overturns_told` with a
  replacement that names the Decision adopting the standard in `permitted_by` (never the lock Decision, which permits
  fills) and cites in its text the statement and a fact on record (rule 11's test; its tier and its single answer are
  the agent's to judge). A told overturn writes no mark.
- ASSUMPTION_FILL: an Assumption the range adds that names the lock Decision in `permitted_by` (filled under
  `advanced.assumptions.gap_filling: record`) needs that setting, and names no loss.
- ASSUMPTION_STANDARDS_GAP: an Assumption the range adds for a gap in the standards, where its owner has
  `advanced.assumptions.gaps_proposed_as_standard_changes` on, is refused: the change to the standard is proposed instead.
"""

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.group_configuration.assumption_settings import AssumptionSettings
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.modules.statements import STATEMENT_TOKEN

LOCK_DECISION_UUID = "d32bf388-83f1-419a-b777-612071c43cf5"  # the Decision a fill under `gap_filling: record` names
DECISION_KIND = "decision"
STANDARDS_GAP_KINDS = frozenset({"missing-standard", "unclear-standard"})
DO_NOT_ASK_AGAIN = "do-not-ask-again"
NO_LOSS = "none"
# A fact is cited to a document (`kind:slug`) or a file by its path, in backticks.
_FACT_CITATION = re.compile(r"`(?:[a-z][a-z0-9-]*:[a-z0-9][a-z0-9.-]*|[^`\s#]+/[^`\s#]+)`")


def _uuids(value: Any, kind: str | None = None) -> tuple[str, ...]:
    entries = value if isinstance(value, list) else []
    return tuple(
        str(entry["document_uuid"])
        for entry in entries
        if isinstance(entry, Mapping) and "document_uuid" in entry and (kind is None or entry.get("document_kind") == kind)
    )


@dataclass(frozen=True)
class AssumptionState:
    """One Assumption record as a revision holds it."""

    assumption_uuid: str
    path: str
    fields: Mapping[str, Any]
    body: str = ""

    @property
    def accepted(self) -> bool:
        return "ratified" in self.fields

    @property
    def owner(self) -> str | None:
        owner = self.fields.get("answer_owned_by_member_uuid")
        return owner if isinstance(owner, str) else None

    @property
    def supersedes(self) -> tuple[str, ...]:
        return _uuids(self.fields.get("supersedes"))

    @property
    def permitted_by_decisions(self) -> tuple[str, ...]:
        return _uuids(self.fields.get("permitted_by"), DECISION_KIND)

    @property
    def told_under_an_adopted_standard(self) -> bool:
        """Whether, as a replacement, it shows what rule 11 lets a told overturn rest on: an adopting Decision in
        `permitted_by` other than the lock Decision, and a statement and a fact on record cited in its text."""
        adopting = [uuid for uuid in self.permitted_by_decisions if uuid != LOCK_DECISION_UUID]
        return bool(adopting) and bool(STATEMENT_TOKEN.search(self.body)) and bool(_FACT_CITATION.search(self.body))


def owner_findings(assumptions: Iterable[AssumptionState]) -> list[Finding]:
    findings = []
    for state in assumptions:
        mark = state.fields.get("ratified")
        member = mark.get("member_uuid") if isinstance(mark, Mapping) else None
        if state.owner is not None and isinstance(member, str) and member != state.owner:
            message = f"accepted by member {member}, but its answer is owned by member {state.owner}: only the owner accepts it"
            findings.append(Finding("ASSUMPTION_OWNER_MATCH", state.path, message))
    return findings


def superseded_accepted_findings(assumptions: Mapping[str, AssumptionState], unasked_of_accepted: Callable[[str], bool]) -> list[Finding]:
    """`unasked_of_accepted(uuid)`: whether the danger setting for accepted Assumptions is on for that one's files."""
    findings = []
    for state in assumptions.values():
        if state.accepted:
            continue
        for replaced in state.supersedes:
            target = assumptions.get(replaced)
            if target is not None and target.accepted and not unasked_of_accepted(replaced):
                message = (
                    f"replaces {target.path}, which its owner accepted, and is not accepted itself: it needs the owner's mark "
                    "(advanced.assumptions.unasked_overturns_of_accepted is off for its files)"
                )
                findings.append(Finding("ASSUMPTION_SUPERSEDED_ACCEPTED", state.path, message))
    return findings


@dataclass(frozen=True)
class RangeAssumptions:
    """The Assumptions at a range's base (the live ones) and tip, the asks at its tip, and, for each Assumption a Change
    opened in the range covers as `altered`, those Changes."""

    base: Mapping[str, AssumptionState]
    head: Mapping[str, AssumptionState]
    asks: tuple[Mapping[str, Any], ...]
    altered_by: Mapping[str, tuple[str, ...]]


def _told_without_asking(assumption_uuid: str, assumptions: RangeAssumptions) -> frozenset[str]:
    """The Assumptions whose overturns the owner said not to be asked about again: each an ask cites, answered so, and
    every Assumption that replaces one of them, however far down the chain."""
    covered = {
        cited
        for ask in assumptions.asks
        if isinstance(ask.get("answered"), Mapping) and ask["answered"].get("answer") == DO_NOT_ASK_AGAIN
        for cited in _uuids(ask.get("cites_assumptions"))
    }
    every = {**assumptions.base, **assumptions.head}
    chain, current, seen = set(), [assumption_uuid], set()
    while current:
        uuid = current.pop()
        if uuid in seen:
            continue
        seen.add(uuid)
        chain.add(uuid)
        state = every.get(uuid)
        current.extend(state.supersedes if state is not None else ())
    return frozenset(chain & covered)


def range_findings(
    assumptions: RangeAssumptions, settings: AssumptionSettings, danger_paths: Callable[[list[str]], Mapping[str, list[str]]]
) -> list[Finding]:
    """Every lock check over a range; `danger_paths` gives the paths each Assumption's danger settings are read on, and
    is called only for an overturn nothing else allows."""
    findings = [
        Finding("ASSUMPTION_LIVE_KEPT", state.path, "a live Assumption is never deleted: overturn it by a replacement that supersedes it")
        for uuid, state in assumptions.base.items()
        if uuid not in assumptions.head
    ]
    added = {uuid: state for uuid, state in assumptions.head.items() if uuid not in assumptions.base}
    replacements: dict[str, list[AssumptionState]] = {}
    for state in added.values():
        for replaced in state.supersedes:
            if replaced in assumptions.base:
                replacements.setdefault(replaced, []).append(state)
    overturned = sorted(set(replacements) | {uuid for uuid in assumptions.altered_by if uuid in assumptions.base})
    unexplained = []
    for uuid in overturned:
        state = assumptions.head.get(uuid) or assumptions.base[uuid]
        if "overturned" in state.fields or _told_without_asking(uuid, assumptions):
            continue
        settled = settings.tells_settled_overturns() and any(r.told_under_an_adopted_standard for r in replacements.get(uuid, []))
        if settled and not state.accepted:
            continue
        unexplained.append(uuid)
    paths = danger_paths(unexplained) if unexplained else {}
    for uuid in unexplained:
        state = assumptions.head.get(uuid) or assumptions.base[uuid]
        if settings.overturns_unasked(state.accepted, paths.get(uuid, [])):
            continue
        how = "replaces" if uuid in replacements else "alters"
        which = "accepted " if state.accepted else ""
        message = (
            f"the range {how} this live {which}Assumption without its owner's agreement: ask the owner and record it with "
            'overturn-assumption, or show it was told under a setting or a "don\'t ask me again" answer'
        )
        findings.append(Finding("ASSUMPTION_OVERTURN_ASKED", state.path, message))
    for state in added.values():
        if state.accepted:
            continue
        if LOCK_DECISION_UUID in state.permitted_by_decisions:
            if not settings.records_fills():
                message = (
                    "names the lock Decision in permitted_by, a fill recorded without asking, "
                    "but advanced.assumptions.gap_filling is `ask`: ask the owner"
                )
                findings.append(Finding("ASSUMPTION_FILL", state.path, message))
            losses = state.fields.get("losses_if_wrong")
            if isinstance(losses, list) and losses != [NO_LOSS]:
                message = f"names a loss ({', '.join(map(str, losses))}), so it is asked, never recorded and passed"
                findings.append(Finding("ASSUMPTION_FILL", state.path, message))
        if state.fields.get("gap_kind") in STANDARDS_GAP_KINDS and settings.proposes_standards_gaps(state.owner):
            message = (
                "fills a gap in the standards for a member who has advanced.assumptions.gaps_proposed_as_standard_changes on: "
                "propose the change to the standard in the repository that owns it, and put it to the member"
            )
            findings.append(Finding("ASSUMPTION_STANDARDS_GAP", state.path, message))
    return findings
