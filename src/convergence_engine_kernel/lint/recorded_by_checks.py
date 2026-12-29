"""RECORDED_BY: a record of a kind that names what made it holds one of the three forms, well formed
(`artifact-types/registry.md` § What Made a Record). ATTESTATION: an attestation states groups of agent forms, each with
the records it applies to. BRIEF_STORED: a stored brief is one, under its own digest, and holds nothing the repository
may not. BRIEF_REUSED: a notice for each brief cited by more than one record, a candidate definition. OBJECTION_RAISED:
an objection an agent recorded names the member who raised it."""

from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from typing import Any

from convergence_engine_kernel.grants.records import fields_of
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.record_kinds import RecordKinds
from convergence_engine_kernel.records.objection_raising import RAISED_FIELD, raised_problems
from convergence_engine_kernel.records.recorded_by import (
    AGENT_DEFINITION_KEY,
    APPLIES_TO_KEY,
    ATTESTATION_KIND,
    ATTESTED_IN_KEY,
    BRIEF_KEY,
    BRIEFS_DIRECTORY,
    MODEL_KEY,
    RECORDED_BY_FIELD,
    SHA256_KEY,
    STATES_RECORDED_BY_FIELD,
    RecordedByContext,
    attested_groups,
    brief_content_problems,
    brief_sha256,
    recorded_by_problems,
    stored_brief_text,
)


def _cited_definition(fields: Mapping[str, Any]) -> Mapping[str, Any] | None:
    recorded_by = fields.get(RECORDED_BY_FIELD)
    cited = recorded_by.get(AGENT_DEFINITION_KEY) if isinstance(recorded_by, Mapping) else None
    return cited if isinstance(cited, Mapping) else None


def cited_definition_uuids(summaries: Iterable[RecordSummary], texts: Callable[[str], str]) -> set[str]:
    """The agent definitions the records' `recorded_by` name, by UUID."""
    found = set()
    for summary in summaries:
        cited = _cited_definition(fields_of(texts(summary.path)) or {})
        if cited is not None and isinstance(cited.get("record_uuid"), str):
            found.add(cited["record_uuid"])
    return found


def _naming_kinds(kinds: RecordKinds) -> frozenset[str]:
    return frozenset(kind.name for kind in kinds.kinds if any(field.name == RECORDED_BY_FIELD for field in kind.fields))


def run_models(summaries: Iterable[RecordSummary], texts: Callable[[str], str], kinds: RecordKinds) -> frozenset[str]:
    """The models that made records here in a run the harness reported: each `recorded_by` in the agent form without
    `attested_in`, which a backfill adds (`guideline:model-pinning` § Known Models)."""
    naming, found = _naming_kinds(kinds), set()
    for summary in summaries:
        if summary.kind_name not in naming:
            continue
        recorded_by = (fields_of(texts(summary.path)) or {}).get(RECORDED_BY_FIELD)
        if isinstance(recorded_by, Mapping) and AGENT_DEFINITION_KEY in recorded_by and ATTESTED_IN_KEY not in recorded_by:
            model = recorded_by.get(MODEL_KEY)
            if isinstance(model, str):
                found.add(model)
    return frozenset(found)


def _cited_brief(value: object) -> str | None:
    brief = value.get(BRIEF_KEY) if isinstance(value, Mapping) else None
    digest = brief.get(SHA256_KEY) if isinstance(brief, Mapping) else None
    return digest if isinstance(digest, str) else None


def check_recorded_by(
    summaries: Iterable[RecordSummary],
    texts: Callable[[str], str],
    kinds: RecordKinds,
    context: RecordedByContext,
    definitions: Mapping[str, tuple[str, str]],
    former_titles: Callable[[str, str], frozenset[str]],
) -> list[Finding]:
    """Each `recorded_by` is one of its forms, well formed, and each brief cited by several records is reported as a
    candidate definition. Whether the field is required is FIELDS_ALLOWED's. `definitions` maps an agent definition's
    UUID to its title and path; a sealed record may keep a title the definition held before (`former_titles`, by UUID
    and path), since a sealed record is never rewritten after a retitle."""
    naming = _naming_kinds(kinds)
    findings: list[Finding] = []
    citing: Counter[str] = Counter()
    for summary in summaries:
        if summary.kind_name not in naming:
            continue
        fields = fields_of(texts(summary.path)) or {}
        if RECORDED_BY_FIELD not in fields:
            continue
        cited = _cited_definition(fields)
        cited_title = cited.get("record_title") if cited is not None else None

        def definition_title(record_uuid: str, sealed: bool = summary.sealed, kept: Any = cited_title) -> str | None:
            if record_uuid not in definitions:
                return None
            title, path = definitions[record_uuid]
            return kept if sealed and kept != title and kept in former_titles(record_uuid, path) else title

        problems = recorded_by_problems(fields[RECORDED_BY_FIELD], replace(context, definition_title=definition_title))
        findings.extend(Finding("RECORDED_BY", summary.path, problem) for problem in problems)
        digest = _cited_brief(fields[RECORDED_BY_FIELD])
        if digest is not None:
            citing[digest] += 1
    findings.extend(
        Finding(
            "BRIEF_REUSED",
            f"{BRIEFS_DIRECTORY}/{digest}.yaml",
            f"cited by {count} records: a brief given unchanged again is a candidate agent definition "
            "(guideline:harness-support § What Made a Record)",
        )
        for digest, count in sorted(citing.items())
        if count > 1
    )
    return findings


def check_attestations(
    summaries: Iterable[RecordSummary], texts: Callable[[str], str], kinds: RecordKinds, context: RecordedByContext
) -> list[Finding]:
    """An attestation's `states_recorded_by` is a list of groups, each the agent form the records it applies to take:
    checked as such a record's value would be, citing the attestation itself; each record a group lists is one of the
    four kinds here (ATTESTATION)."""
    listed = list(summaries)
    naming_kinds = _naming_kinds(kinds)
    naming = {summary.record_uuid for summary in listed if summary.kind_name in naming_kinds}
    findings: list[Finding] = []
    for summary in listed:
        if summary.kind_name != ATTESTATION_KIND:
            continue
        groups, shape_problems = attested_groups((fields_of(texts(summary.path)) or {}).get(STATES_RECORDED_BY_FIELD))
        findings.extend(Finding("ATTESTATION", summary.path, problem) for problem in shape_problems)
        itself = {"record_kind": ATTESTATION_KIND, "record_uuid": summary.record_uuid, "record_title": summary.title}
        own = replace(context, attestation_title={summary.record_uuid: summary.title}.get)
        for group in groups:
            problems = recorded_by_problems({**group.recorded_by, ATTESTED_IN_KEY: itself}, own)
            findings.extend(
                Finding("ATTESTATION", summary.path, problem.replace(RECORDED_BY_FIELD, STATES_RECORDED_BY_FIELD, 1))
                for problem in problems
            )
            unknown = sorted(set(group.record_uuids or ()) - naming)
            if unknown:
                findings.append(
                    Finding(
                        "ATTESTATION",
                        summary.path,
                        f"{APPLIES_TO_KEY} names no record here of a kind that names what made it: {', '.join(unknown)}",
                    )
                )
    return findings


OBJECTION_KIND = "objection"


def check_objections_raised(summaries: Iterable[RecordSummary], texts: Callable[[str], str]) -> list[Finding]:
    """An objection an agent recorded names the member who raised it and when they stated it, on its day; a member's own
    names none (OBJECTION_RAISED)."""
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name != OBJECTION_KIND:
            continue
        fields = fields_of(texts(summary.path)) or {}
        problems = raised_problems(fields.get(RAISED_FIELD), fields.get(RECORDED_BY_FIELD), fields.get("raised_on"))
        findings.extend(Finding("OBJECTION_RAISED", summary.path, problem) for problem in problems)
    return findings


def check_stored_briefs(
    paths: Iterable[str], texts: Callable[[str], str], personal_data_permitted: bool, forbidden_terms: tuple[str, ...]
) -> list[Finding]:
    """Each file in `briefs/` holds one brief under the digest it is named by, with nothing the repository may not hold."""
    findings: list[Finding] = []
    for path in paths:
        if not path.startswith(f"{BRIEFS_DIRECTORY}/"):
            continue
        brief = stored_brief_text(texts(path)) if path.endswith(".yaml") else None
        if brief is None:
            findings.append(
                Finding("BRIEF_STORED", path, f"a file in {BRIEFS_DIRECTORY}/ is `{{sha256}}.yaml` holding `brief: |` and nothing else")
            )
            continue
        if path != f"{BRIEFS_DIRECTORY}/{brief_sha256(brief)}.yaml":
            findings.append(Finding("BRIEF_STORED", path, f"is named by its brief's digest: {BRIEFS_DIRECTORY}/{brief_sha256(brief)}.yaml"))
        findings.extend(
            Finding("BRIEF_STORED", path, problem) for problem in brief_content_problems(brief, personal_data_permitted, forbidden_terms)
        )
    return findings
