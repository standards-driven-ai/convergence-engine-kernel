"""Lint's checks of a record's scope across the repository (artifact-types/registry.md § The Record Header, rule 8).

- SCOPE_RESOLVES: a record at the repository's home whose scope names a standard module names one the repository holds or
  selects, by its UUID, with that module's slug. (A record inside a standard module is checked against it by FIELD_VALUE.)
- CHANGE_SCOPE: a Change's scope agrees with the records it covers: their one scope when they share it; where they span
  several, one of theirs or repository-wide.
"""

from collections.abc import Callable, Iterable, Mapping

from convergence_engine_kernel.grants.records import fields_of
from convergence_engine_kernel.lint.checks import RecordSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.record_scopes import RecordScope, change_scope_problem, unresolved_module_problem
from convergence_engine_kernel.versions.change_records import COVERS_FIELD

CHANGE_KIND = "change"


def check_scopes_resolve(
    local: Iterable[RecordSummary], known_modules: Mapping[str, str], is_inside_a_module: Callable[[str], bool]
) -> list[Finding]:
    """SCOPE_RESOLVES. `known_modules` maps the UUID of each standard module the repository holds or selects to its slug."""
    findings = []
    for summary in local:
        if summary.scope is None or is_inside_a_module(summary.path):
            continue
        problem = unresolved_module_problem(summary.scope, known_modules)
        if problem is not None:
            findings.append(Finding("SCOPE_RESOLVES", summary.path, f"scope {problem}"))
    return findings


def covered_scopes(fields: Mapping[str, object], scope_of: Mapping[str, RecordScope]) -> list[RecordScope]:
    """The scopes of the records a Change covers that this repository holds and whose scope is readable."""
    entries = fields.get(COVERS_FIELD)
    if not isinstance(entries, list):
        return []
    found = []
    for entry in entries:
        record_uuid = entry.get("record_uuid") if isinstance(entry, Mapping) else None
        if isinstance(record_uuid, str) and record_uuid in scope_of:
            found.append(scope_of[record_uuid])
    return found


def check_change_scopes(local: list[RecordSummary], texts: Callable[[str], str]) -> list[Finding]:
    """CHANGE_SCOPE, over the repository's own records."""
    scope_of = {summary.record_uuid: summary.scope for summary in local if summary.scope is not None}
    findings = []
    for summary in local:
        if summary.kind_name != CHANGE_KIND or summary.scope is None:
            continue
        problem = change_scope_problem(summary.scope, covered_scopes(fields_of(texts(summary.path)) or {}, scope_of))
        if problem is not None:
            findings.append(Finding("CHANGE_SCOPE", summary.path, f"scope {problem}"))
    return findings
