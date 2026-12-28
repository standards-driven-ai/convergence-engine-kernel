"""RECORDED_BY: a record of a kind that names what made it names one agent definition at a version and a pinned model, or
one member (`artifact-types/registry.md` § What Made a Record)."""

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from convergence_engine_kernel.grants.records import fields_of
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.record_kinds import RecordKinds
from convergence_engine_kernel.records.recorded_by import AGENT_DEFINITION_KEY, RECORDED_BY_FIELD, recorded_by_problems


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


def check_recorded_by(
    summaries: Iterable[RecordSummary],
    texts: Callable[[str], str],
    kinds: RecordKinds,
    pinned_models: frozenset[str] | None,
    reference_problem: Callable[[Any], str | None],
    definitions: Mapping[str, tuple[str, str]],
    former_titles: Callable[[str, str], frozenset[str]],
) -> list[Finding]:
    """Each `recorded_by` is one of its two forms, well formed. Whether the field is required is FIELDS_ALLOWED's.
    `definitions` maps an agent definition's UUID to its title and path; a sealed record may keep a title the definition
    held before (`former_titles`, by UUID and path), since a sealed record is never rewritten after a retitle."""
    naming = {kind.name for kind in kinds.kinds if any(field.name == RECORDED_BY_FIELD for field in kind.fields)}
    findings: list[Finding] = []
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

        problems = recorded_by_problems(fields[RECORDED_BY_FIELD], pinned_models, reference_problem, definition_title)
        findings.extend(Finding("RECORDED_BY", summary.path, problem) for problem in problems)
    return findings
