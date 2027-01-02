"""The eight measures, computed from what was recorded and what the repository holds. Pure."""

import datetime
import statistics
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from convergence_engine_kernel.measures.events import MeasureEvent
from convergence_engine_kernel.measures.switches import switch_key

INTAKE_GUARDRAIL = "intake-completeness"
SENT_BACK_CLASSES = frozenset({"violation", "escalation"})


@dataclass(frozen=True)
class RunLogSummary:
    branch: str
    ran_at: datetime.datetime
    catches: tuple[tuple[str, str], ...]  # (guardrail, verdict class)


@dataclass(frozen=True)
class AddedDecision:
    added_on: datetime.date  # decided_on
    slug: str
    ratified: bool


@dataclass(frozen=True)
class StandardUse:
    cited_as: str  # guideline:{slug} or registry:{slug}
    path: str
    loaded: bool  # the context tool gave its file in some call
    cited: bool  # another file cites it (an index row listing it does not count)


@dataclass(frozen=True)
class AskSummary:
    asked_at: datetime.datetime
    assumption_uuids: tuple[str, ...]  # the Assumptions it is about; none for an ask put before a gap is first filled
    losses_found: bool  # its losses_if_wrong names a loss, not `none`
    would_have_gone_ahead: bool  # the agent's own note
    answer: str | None  # a value of registry:ask-answers, or None while unanswered


@dataclass(frozen=True)
class AskRecords:
    asks: tuple[AskSummary, ...] = ()
    assumption_losses_found: tuple[bool, ...] = ()  # for each Assumption: whether its losses_if_wrong names a loss


# The answers that let the agent's recommendation stand; any other answer changed the outcome.
ANSWERS_KEEPING_RECOMMENDATION = frozenset({"go-ahead", "no-view", "do-not-ask-again"})


def _of(events: Iterable[MeasureEvent], name: str, since: datetime.datetime | None) -> list[MeasureEvent]:
    return [event for event in events if event.event == name and (since is None or event.at >= since)]


def _median(values: Sequence[int]) -> str:
    return f"{statistics.median(values):g}" if values else "none"


def intake_attestations(events: list[MeasureEvent], logs: list[RunLogSummary], since: datetime.datetime | None) -> list[str]:
    intakes = _of(events, "intake", since)
    by_state = Counter(event.fields["attested"] for event in intakes)
    reminders = sum(1 for event in intakes if "reminded_by" in event.fields)
    catches = sum(1 for log in logs for by, _ in log.catches if by == INTAKE_GUARDRAIL)
    runs = len(logs)
    return [
        f"attestations recorded: {len(intakes)} (full {by_state['full']}, partial {by_state['partial']}, none {by_state['none']})",
        f"attestations a guardrail had to prompt: {reminders}",
        f"battery runs: {runs}; of them, {INTAKE_GUARDRAIL} catches: {catches}" + (f" ({catches / runs:.2f} a run)" if runs else ""),
    ]


def requests_and_outcomes(events: list[MeasureEvent], logs: list[RunLogSummary], since: datetime.datetime | None) -> list[str]:
    requests = _of(events, "request", since)
    outcomes = Counter(event.fields["outcome"] for event in requests)
    held = [event for event in requests if event.fields["outcome"] != "done"]
    flagged = Counter(event.fields.get("flagged_at", "unstated") for event in held)
    full_branches = {event.branch for event in _of(events, "intake", since) if event.fields["attested"] == "full"}
    intake_branches = {event.branch for event in _of(events, "intake", since)}
    findings_full = [len(log.catches) for log in logs if log.branch in full_branches]
    findings_partial = [len(log.catches) for log in logs if log.branch in intake_branches - full_branches]
    sessions = {event.session or event.branch for event in requests}
    return [
        f"requests recorded: {len(requests)} across {len(sessions)} session(s) (done {outcomes['done']}, "
        f"deferred {outcomes['deferred']}, declined {outcomes['declined']})",
        f"deferrals and declines flagged at the start: {flagged['start']}; found at the end: {flagged['end']}; "
        f"unstated: {flagged['unstated']}",
        f"findings a run, median: {_median(findings_full)} where intake ran in full ({len(findings_full)} run(s)); "
        f"{_median(findings_partial)} where it did not ({len(findings_partial)} run(s))",
    ]


def questions_standards_answered(events: list[MeasureEvent], since: datetime.datetime | None) -> list[str]:
    questions = _of(events, "question", since)
    by_standard = Counter(event.fields["answered_by"] for event in questions)
    lines = [f"questions put to a person that a standard already answered: {len(questions)}"]
    lines += [f"  {standard}: {count}" for standard, count in by_standard.most_common()]
    return lines


def decisions_sent_for_ratification(decisions: list[AddedDecision], since: datetime.datetime | None) -> list[str]:
    kept = [decision for decision in decisions if since is None or decision.added_on >= since.date()]
    by_week = Counter(f"{decision.added_on.isocalendar().year}-W{decision.added_on.isocalendar().week:02d}" for decision in kept)
    ratified = sum(1 for decision in kept if decision.ratified)
    lines = [f"new Decisions: {len(kept)}; ratified since: {ratified}; still drafts: {len(kept) - ratified}"]
    lines += [f"  {week}: {count}" for week, count in sorted(by_week.items())]
    return lines


def review_send_backs(logs: list[RunLogSummary], since: datetime.datetime | None) -> list[str]:
    kept = [log for log in logs if since is None or log.ran_at >= since]
    by_branch: dict[str, int] = {}
    for log in kept:
        by_branch[log.branch] = by_branch.get(log.branch, 0) + sum(1 for _, verdict in log.catches if verdict in SENT_BACK_CLASSES)
    runs = Counter(log.branch for log in kept)
    return [
        f"branches reviewed: {len(by_branch)}; work sent back (violations and escalations caught) a branch, median: "
        f"{_median(list(by_branch.values()))}, most: {max(by_branch.values(), default=0)}",
        f"battery runs a branch, median: {_median(list(runs.values()))}",
    ]


def blind_reader_agreement(events: list[MeasureEvent], since: datetime.datetime | None) -> list[str]:
    readings = _of(events, "blind-readers", since)
    agreed = sum(1 for event in readings if event.fields["agreed"] == "yes")
    share = f" ({agreed / len(readings):.0%})" if readings else ""
    return [f"blind readings compared: {len(readings)}; the two readers agreed: {agreed}{share}"]


def unused_standards(standards: list[StandardUse]) -> list[str]:
    neither = sorted(standard.cited_as for standard in standards if not standard.loaded and not standard.cited)
    never_loaded = sum(1 for standard in standards if not standard.loaded)
    never_cited = sum(1 for standard in standards if not standard.cited)
    lines = [
        f"standards: {len(standards)}; never loaded through the context tool: {never_loaded}; never cited: {never_cited}; "
        f"neither: {len(neither)}"
    ]
    lines += [f"  {cited_as}" for cited_as in neither]
    return lines


def assumption_asks(documents: AskRecords, since: datetime.datetime | None) -> list[str]:
    """How often members are asked about gaps and overturns, how they answer, and how often the agent's own view was wrong."""
    asks = [ask for ask in documents.asks if since is None or ask.asked_at >= since]
    answered = [ask for ask in asks if ask.answer is not None]
    by_answer = Counter(ask.answer for ask in answered)
    per_assumption = Counter(uuid for ask in asks for uuid in ask.assumption_uuids)
    first_fill_with_loss = sum(1 for ask in asks if not ask.assumption_uuids and ask.losses_found)
    overruled = sum(1 for ask in answered if ask.would_have_gone_ahead and ask.answer not in ANSWERS_KEEPING_RECOMMENDATION)
    lines = [
        f"asks put: {len(asks)}; answered: {len(answered)}",
        f"asks an Assumption, median: {_median(list(per_assumption.values()))}, most: {max(per_assumption.values(), default=0)}",
        f"asks before a gap was first filled whose fill names a loss: {first_fill_with_loss}",
        f"answered where the agent would have gone ahead and the answer changed the outcome: {overruled}",
        f"Assumptions: {len(documents.assumption_losses_found)}; naming a loss: {sum(documents.assumption_losses_found)}",
    ]
    lines += [f"  {answer}: {count}" for answer, count in by_answer.most_common()]
    return lines


MEASURE_TITLES = {
    "intake-attestations": "1. Intake attestations, beside guardrail runs",
    "requests-and-outcomes": "2. Requests per session and what became of them",
    "questions-standards-answered": "3. Questions a standard already answered",
    "decisions-sent-for-ratification": "4. New Decisions sent for ratification",
    "review-send-backs": "5. Work sent back by review",
    "blind-reader-agreement": "6. Blind readers' agreement",
    "unused-standards": "7. Standards never loaded or cited",
    "assumption-asks": "8. Asks about gaps and overturns, and their answers",
}


def render_report(
    events: list[MeasureEvent],
    logs: list[RunLogSummary],
    decisions: list[AddedDecision],
    standards: list[StandardUse],
    since: datetime.datetime | None,
    switched_on: Iterable[str],
    asks: AskRecords | None = None,
) -> str:
    """Every measure switched on, computed; every other one named as off, with the switch that turns it on."""
    logs = [log for log in logs if since is None or log.ran_at >= since]
    on = frozenset(switched_on)
    sections = {
        "intake-attestations": intake_attestations(events, logs, since),
        "requests-and-outcomes": requests_and_outcomes(events, logs, since),
        "questions-standards-answered": questions_standards_answered(events, since),
        "decisions-sent-for-ratification": decisions_sent_for_ratification(decisions, since),
        "review-send-backs": review_send_backs(logs, since),
        "blind-reader-agreement": blind_reader_agreement(events, since),
        "unused-standards": unused_standards(standards),
        "assumption-asks": assumption_asks(asks or AskRecords(), since),
    }
    out: list[str] = []
    for slug, lines in sections.items():
        shown = lines if slug in on else [f"off: turn it on with {switch_key(slug)}"]
        out += [f"## {MEASURE_TITLES[slug]}", "", *shown, ""]
    return "\n".join(out)
