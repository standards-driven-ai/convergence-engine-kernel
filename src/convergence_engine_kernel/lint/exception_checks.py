"""Lint's checks of Assumptions and waivers, and the waivers' effect on findings (guideline:assumptions-objections-and-waivers).

An Assumption not yet accepted by the member who owns its answer names what permitted filling the gap without asking
(ASSUMPTION_GATE). A waiver names a check lint knows or a guardrail this repository holds, at a path that exists
(WAIVER_TARGET); it applies only once marked, and only while the file it covers is unchanged since it was signed, so it
never covers more than was signed (WAIVER_LAPSED otherwise). A finding a waiver covers is reported as a notice (WAIVED).
Lint never reads today's date: a waiver past its `expires_on` still applies here, and is reported by a query that passes
the date.
"""

import hashlib
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.grants.records import fields_of
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.findings import CHECK_IDS, FAIL_CLOSED_CHECK_IDS, Finding

ASSUMPTION_KIND = "assumption"
WAIVER_KIND = "waiver"
GUARDRAIL_PREFIX = "guardrail:"
FINGERPRINT_LENGTH = 12
SHA256_HEX_LENGTH = 64
# A waiver never covers the checks that keep waivers honest, nor a check that fails closed.
UNWAIVABLE_CHECK_IDS = frozenset({"WAIVER_TARGET", "WAIVER_LAPSED", "WAIVED"}) | FAIL_CLOSED_CHECK_IDS


def content_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def finding_fingerprint(check_id: str, path: str, message: str) -> str:
    """One finding's identity: its check, its path and its message, hashed, so a waiver can name it alone."""
    return hashlib.sha256(f"{check_id}\0{path}\0{message}".encode()).hexdigest()[:FINGERPRINT_LENGTH]


@dataclass(frozen=True)
class Waiver:
    path: str
    slug: str
    waives_check: str
    applies_to_path: str
    finding_fingerprint: str | None

    def covers(self, finding: Finding) -> bool:
        return (
            finding.check_id == self.waives_check
            and finding.path == self.applies_to_path
            and (
                self.finding_fingerprint is None
                or self.finding_fingerprint == finding_fingerprint(finding.check_id, finding.path, finding.message)
            )
        )


def check_assumption_gates(summaries: Iterable[RecordSummary], texts: Callable[[str], str]) -> list[Finding]:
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


def _waiver_target_problems(fields: Mapping[str, Any], guardrail_slugs: frozenset[str], exists: Callable[[str], bool]) -> list[str]:
    problems = []
    check = fields.get("waives_check")
    if isinstance(check, str) and check.startswith(GUARDRAIL_PREFIX):
        if check.removeprefix(GUARDRAIL_PREFIX) not in guardrail_slugs:
            problems.append(f"waives_check names {check}, a guardrail this repository does not hold")
    elif check not in CHECK_IDS or check in UNWAIVABLE_CHECK_IDS:
        problems.append(f"waives_check names {check!r}, which is neither a lint check a waiver may cover nor guardrail:{{slug}}")
    target = fields.get("applies_to_path")
    if not isinstance(target, str) or not exists(target):
        problems.append(f"applies_to_path names {target!r}, which is not a file here")
    digest = fields.get("content_sha256")
    if not isinstance(digest, str) or len(digest) != SHA256_HEX_LENGTH or any(c not in "0123456789abcdef" for c in digest):
        problems.append("content_sha256 is the SHA-256 of the file at applies_to_path when the waiver was signed, in lowercase hex")
    fingerprint = fields.get("finding_fingerprint")
    if fingerprint is not None and (not isinstance(fingerprint, str) or len(fingerprint) != FINGERPRINT_LENGTH):
        problems.append(f"finding_fingerprint is {FINGERPRINT_LENGTH} hex digits, as `engine-record new waiver --finding` computes it")
    return problems


def read_waivers(
    summaries: Iterable[RecordSummary],
    texts: Callable[[str], str],
    guardrail_slugs: frozenset[str],
    exists: Callable[[str], bool],
) -> tuple[list[Waiver], list[Finding]]:
    """The waivers in force here (well formed, marked, and over an unchanged file), and what is wrong with the others."""
    waivers: list[Waiver] = []
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name != WAIVER_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        problems = _waiver_target_problems(fields, guardrail_slugs, exists)
        if problems:
            findings.extend(Finding("WAIVER_TARGET", summary.path, problem) for problem in problems)
            continue
        if "ratified" not in fields:
            continue  # a draft waiver applies to nothing; its mark is what lets a finding pass
        if content_sha256(texts(fields["applies_to_path"])) != fields["content_sha256"]:
            findings.append(
                Finding(
                    "WAIVER_LAPSED",
                    summary.path,
                    f"{fields['applies_to_path']} changed since the waiver was signed, so it no longer applies",
                )
            )
            continue
        waivers.append(
            Waiver(summary.path, summary.slug, fields["waives_check"], fields["applies_to_path"], fields.get("finding_fingerprint"))
        )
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
