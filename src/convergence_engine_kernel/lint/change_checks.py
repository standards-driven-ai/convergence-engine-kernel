"""Lint's checks of a Change's sign-off (`artifact-types/registry.md` § Change).

A Change with any path that requires a member's signature (`change_signer`, resolved for each path by its deepest
directory that sets it) carries the member's `ratified` mark; one whose paths require none carries that mark or
`guardrail_passed`, the mark that the guardrails for unsigned Changes passed it. Never both. A Change carrying neither
is a draft awaiting its sign-off. The member's mark itself, its capability and its grant, is checked as every mark is.
"""

import datetime
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from yaml import YAMLError

from convergence_engine_kernel.configuration.resolution import ResolvedSetting
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.grants.records import fields_of
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.record_fields import source_problem
from convergence_engine_kernel.record_kinds import SLUG_PATTERN
from convergence_engine_kernel.review.sign_off import SignOffRequirement, sign_off_line, sign_off_requirement
from convergence_engine_kernel.versions.change_records import COVERING_EFFECTS, COVERS_FIELD

CHANGE_KIND = "change"
GUARDRAIL_PASSED_FIELDS = ("guardrails", "passed_at", "source")


def _utc_time(value: Any) -> datetime.datetime | None:
    """A date and time whose offset is zero; YAML reads an unquoted one as a datetime, a quoted one as text."""
    if isinstance(value, str):
        try:
            value = datetime.datetime.fromisoformat(value)
        except ValueError:
            return None
    if not isinstance(value, datetime.datetime) or value.utcoffset() != datetime.timedelta(0):
        return None
    return value


def guardrail_passed_problems(value: Any) -> list[str]:
    """What is wrong with a `guardrail_passed` mark, each as a phrase; empty when it is well formed."""
    if not isinstance(value, Mapping) or set(value) != set(GUARDRAIL_PASSED_FIELDS):
        return [f"guardrail_passed holds exactly {', '.join(GUARDRAIL_PASSED_FIELDS)}"]
    problems = []
    guardrails = value["guardrails"]
    if (
        not isinstance(guardrails, list)
        or not guardrails
        or not all(isinstance(slug, str) and SLUG_PATTERN.match(slug) for slug in guardrails)
    ):
        problems.append("guardrail_passed.guardrails lists the slugs of the guardrails that passed the Change")
    if _utc_time(value["passed_at"]) is None:
        problems.append("guardrail_passed.passed_at is the time in UTC (2026-12-07T11:36:00Z)")
    problem = source_problem(value["source"])
    if problem:
        problems.append(f"guardrail_passed.source {problem}")
    return problems


def covers_records_problems(value: Any) -> list[str]:
    """What is wrong with a Change's `covers_records`, each as a phrase; empty when every entry is well formed."""
    if not isinstance(value, list):
        return [f"{COVERS_FIELD} is a list of {{record_uuid, effect}}"]
    problems = []
    for number, entry in enumerate(value, start=1):
        if not isinstance(entry, Mapping) or set(entry) != {"record_uuid", "effect"}:
            problems.append(f"{COVERS_FIELD} entry {number} holds exactly record_uuid and effect")
            continue
        if uuid_version(entry["record_uuid"]) is None:
            problems.append(f"{COVERS_FIELD} entry {number}: record_uuid is not a UUID")
        if entry["effect"] not in COVERING_EFFECTS:
            problems.append(f"{COVERS_FIELD} entry {number}: effect is one of {', '.join(COVERING_EFFECTS)}")
    return problems


def check_change_coverage(summaries: Iterable[RecordSummary], texts: Callable[[str], str]) -> list[Finding]:
    """Each Change's `covers_records`, which the version index reads, is well formed (CHANGE_COVERS)."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name != CHANGE_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        if COVERS_FIELD in fields:
            findings.extend(Finding("CHANGE_COVERS", summary.path, problem) for problem in covers_records_problems(fields[COVERS_FIELD]))
    return findings


def change_sign_off_findings(path: str, fields: Mapping[str, Any], requirement: SignOffRequirement) -> list[Finding]:
    signed, passed = "ratified" in fields, "guardrail_passed" in fields
    if signed and passed:
        return [Finding("CHANGE_SIGN_OFF", path, "carries both a member's signature and guardrail_passed; a Change carries one")]
    if passed:
        findings = [Finding("CHANGE_SIGN_OFF", path, problem) for problem in guardrail_passed_problems(fields["guardrail_passed"])]
        if requirement.required:
            findings.append(
                Finding(
                    "CHANGE_SIGN_OFF",
                    path,
                    f"its paths require a member's signature; a guardrail's pass does not stand in. {sign_off_line(requirement)}",
                )
            )
        return findings
    if not signed:
        needs = "a member's signature" if requirement.required else "a member's signature or guardrail_passed"
        return [Finding("CHANGE_UNSIGNED", path, f"a draft until it carries {needs}. {sign_off_line(requirement)}")]
    return []


def check_change_sign_offs(
    summaries: Iterable[RecordSummary], texts: Callable[[str], str], change_signer: Callable[[str], ResolvedSetting]
) -> list[Finding]:
    """Each Change's sign-off against what its `changed_paths` require, each path's `review.change_signer` as the settings
    resolve it."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name != CHANGE_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        paths = fields.get("changed_paths")
        if not isinstance(paths, list) or not all(isinstance(changed, str) for changed in paths):
            continue  # the record checks report the field
        try:
            requirement = sign_off_requirement(paths, change_signer)
        except (MalformedRecord, YAMLError) as error:
            findings.append(Finding("CHANGE_SIGN_OFF", summary.path, f"its sign-off cannot be resolved: {str(error).splitlines()[0]}"))
            continue
        findings.extend(change_sign_off_findings(summary.path, fields, requirement))
    return findings
