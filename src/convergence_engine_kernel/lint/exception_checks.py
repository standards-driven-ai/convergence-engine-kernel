"""Lint's checks of Assumptions and waivers, and the waivers' effect on findings (guideline:assumptions-objections-and-waivers).

An Assumption not yet accepted by the member who owns its answer names what permitted filling the gap without asking
(ASSUMPTION_GATE) and where its gap is (ASSUMPTION_GAP_IN, unless the owner's setting makes it optional), and its
overturn, where it has one, is the mark `overturn_problems` describes (ASSUMPTION_OVERTURN). An Assumption and an ask
each hold the agent's judgement of the losses a wrong fill risks, `none` standing alone (LOSSES_IF_WRONG); an ask holds
the agent's view of it (ASK_AGENT_VIEW) and, once answered, the member's answer as a mark (ASK_ANSWERED). A waiver names
a lint check a waiver may cover, or one guardrail in force here (the pinned kernel's, a selected standard module's or
the repository's own, with no other in force under its slug), at a file that exists (WAIVER_TARGET); it applies only
once marked, and only while the file it covers is unchanged since it was signed, so it never covers more than was signed
(WAIVER_LAPSED otherwise). A finding a waiver covers is reported as a notice (WAIVED). The form of each field (a
reference, a check ID, a path, a digest, a fingerprint) is its type's, reported once by FIELD_VALUE, REFERENCE_OBJECT,
REFERENCE_RESOLVES or FIELDS_ALLOWED; a waiver whose fields fail them covers nothing, and WAIVER_TARGET does not report
the same fault again. Lint never reads today's date: a waiver past its `expires_on` still applies here, and is reported
by a query that passes the date.
"""

import hashlib
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.documents.asks import AGENT_VIEW_FIELD, ANSWERED_FIELD, ASK_KIND, agent_view_problems, answered_problems
from convergence_engine_kernel.documents.assumption_lock import AssumptionState, owner_findings, superseded_accepted_findings
from convergence_engine_kernel.documents.guardrails_in_force import GuardrailsBySlug, ambiguity
from convergence_engine_kernel.documents.losses import LOSSES_FIELD, losses_problem
from convergence_engine_kernel.documents.overturn import CHANGE_KIND, OVERTURNED_FIELD, overturn_problems
from convergence_engine_kernel.grants.documents import fields_of
from convergence_engine_kernel.lint.checks import (
    FINGERPRINT_LENGTH,
    DocumentSummary,
    is_fingerprint,
    is_lint_check,
    is_repository_path,
    is_sha256,
)
from convergence_engine_kernel.lint.findings import FAIL_CLOSED_CHECK_IDS, Finding

ASSUMPTION_KIND = "assumption"
WAIVER_KIND = "waiver"
GUARDRAIL_KIND = "guardrail"
# A guardrail's findings are reported under `guardrail:{slug}`, the check ID a guardrail waiver covers.
GUARDRAIL_PREFIX = "guardrail:"
WAIVES_GUARDRAIL_FIELD = "waives_guardrail"
WAIVES_LINT_CHECK_FIELD = "waives_lint_check"
# A waiver never covers the checks that keep waivers honest, nor a check that fails closed.
UNWAIVABLE_CHECK_IDS = frozenset({"WAIVER_TARGET", "WAIVER_LAPSED", "WAIVED"}) | FAIL_CLOSED_CHECK_IDS


def content_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def finding_fingerprint(check_id: str, path: str, message: str) -> str:
    """One finding's identity: its check, its path and its message, hashed, so a waiver can name it alone."""
    return hashlib.sha256(f"{check_id}\0{path}\0{message}".encode()).hexdigest()[:FINGERPRINT_LENGTH]


def guardrail_check_id(guardrail_slug: str) -> str:
    return f"{GUARDRAIL_PREFIX}{guardrail_slug}"


@dataclass(frozen=True)
class Waiver:
    path: str
    slug: str
    check_id: str  # the check ID the findings it covers carry: a lint check's, or `guardrail:{slug}`
    applies_to_path: str
    finding_fingerprint: str | None

    def covers(self, finding: Finding) -> bool:
        return (
            finding.check_id == self.check_id
            and finding.path == self.applies_to_path
            and (
                self.finding_fingerprint is None
                or self.finding_fingerprint == finding_fingerprint(finding.check_id, finding.path, finding.message)
            )
        )


def check_assumption_gates(summaries: Iterable[DocumentSummary], texts: Callable[[str], str]) -> list[Finding]:
    """An Assumption its owner has not accepted names what permitted it (ASSUMPTION_GATE)."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name != ASSUMPTION_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        if "ratified" not in fields and not fields.get("permitted_by"):
            findings.append(
                Finding(
                    "ASSUMPTION_GATE",
                    summary.path,
                    "not accepted by the member who owns its answer, and names nothing in permitted_by that lets it stand meanwhile",
                )
            )
    return findings


GAP_IN_FIELD = "gap_in"
OWNER_FIELD = "answer_owned_by_member_uuid"


def check_assumption_gaps(
    summaries: Iterable[DocumentSummary], texts: Callable[[str], str], gap_in_optional_for: Callable[[str | None], bool]
) -> list[Finding]:
    """An Assumption names where its gap is in `gap_in`, unless `advanced.assumptions.gap_in_optional` is on for its owner,
    or for the group where it names none (ASSUMPTION_GAP_IN); the entries' form is REFERENCE_OBJECT's."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name != ASSUMPTION_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        if fields.get(GAP_IN_FIELD):
            continue
        owner = fields.get(OWNER_FIELD)
        if not gap_in_optional_for(owner if isinstance(owner, str) else None):
            message = (
                "names no gap_in: the document where its gap is, or the nearest document that would hold it"
                " (a member may make it optional for their own Assumptions: advanced.assumptions.gap_in_optional)"
            )
            findings.append(Finding("ASSUMPTION_GAP_IN", summary.path, message))
    return findings


def check_assumption_overturns(
    summaries: Iterable[DocumentSummary], texts: Callable[[str], str], reference_problem: Callable[[Any], str | None]
) -> list[Finding]:
    """An Assumption's `overturned` names the member, the mark that the overturn was agreed, when it was stated, in UTC, and a
    Change here that applies it (ASSUMPTION_OVERTURN)."""
    listed = list(summaries)
    change_titles = {summary.document_uuid: summary.title for summary in listed if summary.kind_name == CHANGE_KIND}
    findings: list[Finding] = []
    for summary in listed:
        if summary.kind_name != ASSUMPTION_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        if OVERTURNED_FIELD in fields:
            problems = overturn_problems(fields[OVERTURNED_FIELD], reference_problem, change_titles.get)
            findings.extend(Finding("ASSUMPTION_OVERTURN", summary.path, problem) for problem in problems)
    return findings


def check_assumption_lock(
    summaries: Iterable[DocumentSummary], texts: Callable[[str], str], unasked_of_accepted: Callable[[str], bool]
) -> list[Finding]:
    """The lock's checks over the documents as they stand: an accepting mark is the owner's (ASSUMPTION_OWNER_MATCH), and an
    accepted Assumption is replaced only by an accepted one unless the danger setting for accepted Assumptions is on for its
    files (ASSUMPTION_SUPERSEDED_ACCEPTED)."""
    states = {
        summary.document_uuid: AssumptionState(summary.document_uuid, summary.path, fields_of(texts(summary.path)) or {})
        for summary in summaries
        if summary.kind_name == ASSUMPTION_KIND
    }
    return owner_findings(states.values()) + superseded_accepted_findings(states, unasked_of_accepted)


def check_asks_and_losses(summaries: Iterable[DocumentSummary], texts: Callable[[str], str], answers: frozenset[str]) -> list[Finding]:
    """An Assumption's and an ask's `losses_if_wrong` hold `none` alone or the losses found (LOSSES_IF_WRONG); an ask's
    `agent_view` holds its four notes (ASK_AGENT_VIEW), and its `answered`, where it has one, the member, an answer of
    `registry:ask-answers` and when it was stated, in UTC (ASK_ANSWERED). A missing required field is FIELD_VALUE's."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name not in (ASSUMPTION_KIND, ASK_KIND):
            continue
        fields = fields_of(texts(summary.path)) or {}
        if LOSSES_FIELD in fields:
            problem = losses_problem(fields[LOSSES_FIELD])
            if problem is not None:
                findings.append(Finding("LOSSES_IF_WRONG", summary.path, problem))
        if summary.kind_name != ASK_KIND:
            continue
        if AGENT_VIEW_FIELD in fields:
            findings.extend(Finding("ASK_AGENT_VIEW", summary.path, problem) for problem in agent_view_problems(fields[AGENT_VIEW_FIELD]))
        if ANSWERED_FIELD in fields:
            problems = answered_problems(fields[ANSWERED_FIELD], answers)
            findings.extend(Finding("ASK_ANSWERED", summary.path, problem) for problem in problems)
    return findings


def _well_typed(fields: Mapping[str, Any]) -> bool:
    """Whether each field holds a value of its type; a waiver whose fields do not is reported by the type's own check."""
    named = [name for name in (WAIVES_GUARDRAIL_FIELD, WAIVES_LINT_CHECK_FIELD) if name in fields]
    fingerprint = fields.get("finding_fingerprint")
    return (
        len(named) == 1
        and (WAIVES_LINT_CHECK_FIELD not in fields or is_lint_check(fields[WAIVES_LINT_CHECK_FIELD]))
        and is_repository_path(fields.get("applies_to_path"))
        and is_sha256(fields.get("content_sha256"))
        and (fingerprint is None or is_fingerprint(fingerprint))
    )


def _waived_check_id(
    fields: Mapping[str, Any], guardrails: GuardrailsBySlug, known_documents: Mapping[str, DocumentSummary]
) -> tuple[str | None, str | None]:
    """The check ID a well-typed waiver covers, or why it covers none; (None, None) when the fault is another check's to report."""
    if WAIVES_LINT_CHECK_FIELD in fields:
        check = fields[WAIVES_LINT_CHECK_FIELD]
        if check in UNWAIVABLE_CHECK_IDS:
            return None, f"{WAIVES_LINT_CHECK_FIELD} names {check}, which no waiver may cover"
        return check, None
    reference = fields[WAIVES_GUARDRAIL_FIELD]
    guardrail_uuid = reference.get("document_uuid") if isinstance(reference, dict) else None
    if not isinstance(guardrail_uuid, str) or reference.get("document_kind") != GUARDRAIL_KIND:
        return None, None  # REFERENCE_OBJECT reports it
    target = known_documents.get(guardrail_uuid)
    if target is not None and target.kind_name != GUARDRAIL_KIND:
        return None, None  # REFERENCE_OBJECT reports it
    named = next(
        (guardrail for holders in guardrails.values() for guardrail in holders if guardrail.guardrail_uuid == guardrail_uuid), None
    )
    if named is None:
        label = guardrail_check_id(target.slug) if target is not None else f"guardrail {guardrail_uuid}"
        in_force = "the pinned kernel's, a selected standard module's or this repository's own"
        return None, f"{WAIVES_GUARDRAIL_FIELD} names {label}, which is not a guardrail in force here ({in_force})"
    holders = guardrails[named.guardrail_slug]
    if len(holders) > 1:
        return None, f"{WAIVES_GUARDRAIL_FIELD} names {ambiguity(named.guardrail_slug, holders)}"
    return guardrail_check_id(named.guardrail_slug), None


def read_waivers(
    summaries: Iterable[DocumentSummary],
    texts: Callable[[str], str],
    known_documents: Mapping[str, DocumentSummary],
    exists: Callable[[str], bool],
    guardrails: GuardrailsBySlug,
) -> tuple[list[Waiver], list[Finding]]:
    """The waivers in force here (well formed, marked, and over an unchanged file), and what is wrong with the others.
    `known_documents` is every document a reference may resolve to, by UUID; `guardrails` are the guardrails in force here, by
    slug (`records.guardrails_in_force`), the ones a waiver may name."""
    waivers: list[Waiver] = []
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name != WAIVER_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        if not _well_typed(fields):
            continue
        check_id, problem = _waived_check_id(fields, guardrails, known_documents)
        problems = [problem] if problem else []
        target = fields["applies_to_path"]
        if not exists(target):
            problems.append(f"applies_to_path names {target!r}, which is not a file here")
        if problems:
            findings.extend(Finding("WAIVER_TARGET", summary.path, problem) for problem in problems)
            continue
        if check_id is None or "ratified" not in fields:
            continue  # a draft waiver applies to nothing; its mark is what lets a finding pass
        if content_sha256(texts(target)) != fields["content_sha256"]:
            lapsed = f"{target} changed since the waiver was signed, so it no longer applies"
            findings.append(Finding("WAIVER_LAPSED", summary.path, lapsed))
            continue
        waivers.append(Waiver(summary.path, summary.slug, check_id, target, fields.get("finding_fingerprint")))
    return waivers, findings


def apply_waivers(findings: Iterable[Finding], waivers: Iterable[Waiver]) -> list[Finding]:
    """Each finding a waiver covers, reported instead as a notice naming the waiver; every other finding unchanged."""
    waivers = list(waivers)
    result: list[Finding] = []
    for finding in findings:
        waiver = next((w for w in waivers if w.covers(finding)), None) if finding.check_id not in UNWAIVABLE_CHECK_IDS else None
        if waiver is None:
            result.append(finding)
        else:
            result.append(Finding("WAIVED", finding.path, f"{finding.check_id} waived by waiver:{waiver.slug}: {finding.message}"))
    return result
