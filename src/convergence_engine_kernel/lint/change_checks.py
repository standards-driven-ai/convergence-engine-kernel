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

from convergence_engine_kernel.document_kinds import SLUG_PATTERN
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.grants.documents import fields_of
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.kernel_data import read_vocabulary
from convergence_engine_kernel.lint.checks import DocumentSummary, source_problem
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.review.sign_off import SignOffRequirement, sign_off_line, sign_off_requirement
from convergence_engine_kernel.versions.change_records import COVERS_FIELD, EFFECTS_VOCABULARY, MEMBER_REQUEST
from convergence_engine_kernel.versions.citations import is_full_commit

ASSUMPTION_UUID_VERSION = 4  # an Assumption is a standing record (document-kinds.yaml)

CHANGE_KIND = "change"
REVIEW_CONFIG_FILE = ".engine-review.yaml"
GUARDRAIL_PASSED_FIELDS = ("guardrails", "passed_at", "source")
REQUEST_UUID_VERSION = 7

ReadConfiguration = Callable[[str], Mapping[str, Any] | None]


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


def covers_documents_problems(value: Any) -> list[str]:
    """What is wrong with a Change's `covers_documents`, each as a phrase; empty when every entry is well formed."""
    if not isinstance(value, list):
        return [f"{COVERS_FIELD} is a list of {{document_uuid, effect}}"]
    effects = read_vocabulary(EFFECTS_VOCABULARY)
    problems = []
    for number, entry in enumerate(value, start=1):
        if not isinstance(entry, Mapping) or set(entry) != {"document_uuid", "effect"}:
            problems.append(f"{COVERS_FIELD} entry {number} holds exactly document_uuid and effect")
            continue
        if uuid_version(entry["document_uuid"]) is None:
            problems.append(f"{COVERS_FIELD} entry {number}: document_uuid is not a UUID")
        if entry["effect"] not in effects:
            problems.append(f"{COVERS_FIELD} entry {number}: effect is one of {', '.join(sorted(effects))}")
    return problems


def check_change_coverage(summaries: Iterable[DocumentSummary], texts: Callable[[str], str]) -> list[Finding]:
    """Each Change's `covers_documents`, which the version index reads, is well formed (CHANGE_COVERS)."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name != CHANGE_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        if COVERS_FIELD in fields:
            findings.extend(Finding("CHANGE_COVERS", summary.path, problem) for problem in covers_documents_problems(fields[COVERS_FIELD]))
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


HistoryPaths = Callable[[], Mapping[str, frozenset[str]]]


def check_change_sign_offs(
    summaries: Iterable[DocumentSummary], texts: Callable[[str], str], read: ReadConfiguration, history_paths: HistoryPaths
) -> list[Finding]:
    """Each Change's sign-off against what its paths require, read from the repository's review configuration. Its paths
    are its `changed_paths` where it stores them, else those of the commits naming it (`history_paths`, read once and only
    when needed), else, before its first commit, the repository root's setting."""
    findings: list[Finding] = []
    named: Mapping[str, frozenset[str]] | None = None
    for summary in summaries:
        if summary.kind_name != CHANGE_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        paths = fields.get("changed_paths")
        if paths is None:
            named = history_paths() if named is None else named
            paths = sorted(named.get(str(fields.get("change_uuid")), frozenset())) or [REVIEW_CONFIG_FILE]
        if not isinstance(paths, list) or not all(isinstance(changed, str) for changed in paths):
            continue  # the document checks report the field
        try:
            requirement = sign_off_requirement(REVIEW_CONFIG_FILE, paths, read)
        except (MalformedDocument, YAMLError) as error:
            findings.append(Finding("CHANGE_SIGN_OFF", summary.path, f"its sign-off cannot be resolved: {str(error).splitlines()[0]}"))
            continue
        findings.extend(change_sign_off_findings(summary.path, fields, requirement))
    return findings


STORED_FIELDS = ("changed_paths", "branch_commits", "assumption_paths", "changed_sections")


def _is_assumption_paths(value: Any) -> bool:
    return isinstance(value, dict) and all(
        isinstance(key, str)
        and uuid_version(key) == ASSUMPTION_UUID_VERSION
        and isinstance(paths, list)
        and all(isinstance(p, str) for p in paths)
        for key, paths in value.items()
    )


def _is_changed_sections(value: Any) -> bool:
    return isinstance(value, dict) and all(
        isinstance(path, str) and isinstance(labels, list) and all(isinstance(label, str) for label in labels)
        for path, labels in value.items()
    )


def check_change_paths_policy(
    summaries: Iterable[DocumentSummary], texts: Callable[[str], str], squash_merge_allowed: bool
) -> list[Finding]:
    """Where squash merging is off, no Change stores `changed_paths`, `branch_commits`, `assumption_paths` or
    `changed_sections`: git gives them (CHANGE_PATHS_POLICY). Where it is on, they are required before the Change merges,
    which `engine-lint commits` checks; `branch_commits` is a list of full commit hashes, `assumption_paths` maps each
    Assumption's UUID to a list of paths, and `changed_sections` each path to a list of section labels, wherever they are."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name != CHANGE_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        if not squash_merge_allowed:
            findings.extend(
                Finding("CHANGE_PATHS_POLICY", summary.path, f"stores {name}, but squash merging is off here, so git gives it: remove it")
                for name in STORED_FIELDS
                if name in fields
            )
        commits = fields.get("branch_commits")
        if "branch_commits" in fields and not (isinstance(commits, list) and all(is_full_commit(commit) for commit in commits)):
            findings.append(Finding("CHANGE_PATHS_POLICY", summary.path, "branch_commits is a list of full, lowercase commit hashes"))
        if "assumption_paths" in fields and not _is_assumption_paths(fields["assumption_paths"]):
            message = "assumption_paths maps each Assumption's UUID to a list of the paths committed under it"
            findings.append(Finding("CHANGE_PATHS_POLICY", summary.path, message))
        if "changed_sections" in fields and not _is_changed_sections(fields["changed_sections"]):
            message = "changed_sections maps each Markdown path to a list of the sections its commits altered"
            findings.append(Finding("CHANGE_PATHS_POLICY", summary.path, message))
    return findings


def request_link_problems(fields: Mapping[str, Any], origins: frozenset[str], reference_problem: Callable[[Any], str | None]) -> list[str]:
    """What is wrong with a Change's `requested_in` and `request_uuid`, each as a phrase; what recorded it is checked as
    WRITTEN_BY, with the other kinds that name what made them."""
    problems = []
    requested_in = fields.get("requested_in")
    if "requested_in" in fields and not (isinstance(requested_in, str) and requested_in in origins):
        if isinstance(requested_in, Mapping):
            problem = reference_problem(requested_in)
            if problem:
                problems.append(f"requested_in, a reference object, {problem}")
        else:
            problems.append(f"requested_in is a value of registry:change-origins ({', '.join(sorted(origins))}) or a reference object")
    if "request_uuid" in fields:
        if uuid_version(fields["request_uuid"]) != REQUEST_UUID_VERSION:
            problems.append("request_uuid is the steward's request UUID (version 7), and nothing else")
        if requested_in != MEMBER_REQUEST:
            problems.append(f"request_uuid is given only with requested_in: {MEMBER_REQUEST}")
    return problems


CONFORMS_TO_FIELD = "conforms_to"
NO_STANDARD_REASON_KEY = "no_standard_reason"
DECISION_KIND = "decision"


def conforms_to_problems(fields: Mapping[str, Any]) -> list[str]:
    """What is wrong with a Change's `conforms_to`, each as a phrase: a standard comes between a Decision and a Change, so a
    Decision is listed only with the reason no standard carries its rule, and only a Decision carries that reason."""
    entries = fields.get(CONFORMS_TO_FIELD)
    problems = []
    for position, entry in enumerate(entries if isinstance(entries, list) else [], start=1):
        if not isinstance(entry, Mapping):
            continue  # REFERENCE_OBJECT reports it
        reason = entry.get(NO_STANDARD_REASON_KEY)
        if entry.get("document_kind") == DECISION_KIND:
            if not (isinstance(reason, str) and reason.strip() and "\n" not in reason):
                problems.append(
                    f"conforms_to entry {position} names a Decision: a standard carries a rule to a Change, so name the standard,"
                    f" or state in {NO_STANDARD_REASON_KEY} why no standard will carry it"
                )
        elif NO_STANDARD_REASON_KEY in entry:
            problems.append(f"conforms_to entry {position}: only a Decision carries {NO_STANDARD_REASON_KEY}")
    for name, value in fields.items():
        if name != CONFORMS_TO_FIELD and _holds_reason(value):
            problems.append(f"{name}: {NO_STANDARD_REASON_KEY} belongs only to a Decision in {CONFORMS_TO_FIELD}")
    return problems


def _holds_reason(value: Any) -> bool:
    if isinstance(value, Mapping):
        return NO_STANDARD_REASON_KEY in value
    return isinstance(value, list) and any(_holds_reason(item) for item in value)


def check_change_conformance(summaries: Iterable[DocumentSummary], texts: Callable[[str], str]) -> list[Finding]:
    """Each Change names the standards it applied, a Decision only where no standard carries its rule (CHANGE_CONFORMS_TO)."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name == CHANGE_KIND:
            fields = fields_of(texts(summary.path)) or {}
            findings.extend(Finding("CHANGE_CONFORMS_TO", summary.path, problem) for problem in conforms_to_problems(fields))
    return findings


def check_change_request_links(
    summaries: Iterable[DocumentSummary],
    texts: Callable[[str], str],
    origins: frozenset[str],
    reference_problem: Callable[[Any], str | None],
) -> list[Finding]:
    """Each Change's link to what asked for it is well formed (CHANGE_REQUEST_LINK)."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name == CHANGE_KIND:
            fields = fields_of(texts(summary.path)) or {}
            findings.extend(
                Finding("CHANGE_REQUEST_LINK", summary.path, problem)
                for problem in request_link_problems(fields, origins, reference_problem)
            )
    return findings
