"""RECORDED_BY: a record of a kind that names what made it names one agent definition at a version and a pinned model, or
one member (`artifact-types/registry.md` § What Made a Record)."""

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from convergence_engine_kernel.grants.records import fields_of
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.record_kinds import RecordKinds
from convergence_engine_kernel.records.recorded_by import RECORDED_BY_FIELD, recorded_by_problems


def check_recorded_by(
    summaries: Iterable[RecordSummary],
    texts: Callable[[str], str],
    kinds: RecordKinds,
    pinned_models: frozenset[str] | None,
    reference_problem: Callable[[Any], str | None],
    definition_titles: Mapping[str, str],
) -> list[Finding]:
    """Each `recorded_by` is one of its two forms, well formed. Whether the field is required is FIELDS_ALLOWED's."""
    naming = {kind.name for kind in kinds.kinds if any(field.name == RECORDED_BY_FIELD for field in kind.fields)}
    findings: list[Finding] = []
    for summary in summaries:
        if summary.kind_name not in naming:
            continue
        fields = fields_of(texts(summary.path)) or {}
        if RECORDED_BY_FIELD in fields:
            problems = recorded_by_problems(fields[RECORDED_BY_FIELD], pinned_models, reference_problem, definition_titles.get)
            findings.extend(Finding("RECORDED_BY", summary.path, problem) for problem in problems)
    return findings
