"""Pure checks on where each citation was read: a merged commit, or a Change in the same request.

A read-at commit is on the default branch's first-parent line, so it names a state already merged; a branch commit is
refused, because a later squash or rebase of that branch would leave it naming nothing. A record changed in the same
request is cited by that Change's UUID instead, and the Change must declare it (guideline:versioning).
"""

from collections.abc import Callable, Mapping

from convergence_engine_kernel.lint.checks import RecordReference, RecordSummary
from convergence_engine_kernel.lint.findings import Finding


def _reference_findings(
    summary: RecordSummary,
    reference: RecordReference,
    is_on_line: Callable[[str], bool],
    declared_by_change: Callable[[str], frozenset[str] | None],
) -> list[Finding]:
    label = f"{reference.field}: {reference.record_title}"
    if reference.read_after_change_uuid is not None:
        declared = declared_by_change(reference.read_after_change_uuid)
        if declared is None:
            return [Finding("READ_AT_COMMIT", summary.path, f"{label}: no Change {reference.read_after_change_uuid} is recorded here")]
        if reference.record_uuid not in declared:
            message = f"{label}: Change {reference.read_after_change_uuid} does not declare the cited record, so it cannot be read after it"
            return [Finding("READ_AT_COMMIT", summary.path, message)]
        return []
    commit = reference.read_at_commit or summary.read_at_commit
    if commit is not None and not is_on_line(commit):
        message = (
            f"{label}: {commit} is not a merged commit on the default branch's first-parent line; cite one that is, never a branch commit"
        )
        return [Finding("READ_AT_COMMIT", summary.path, message)]
    return []


def check_read_points(
    local: list[RecordSummary],
    local_uuids: frozenset[str],
    is_on_line: Callable[[str], bool],
    declared_by_change: Callable[[str], frozenset[str] | None],
) -> list[Finding]:
    """Every citation of a record this repository holds is read at a merged commit or after a Change that declares it.

    A record held elsewhere (another workspace, the pinned kernel) is checked where it is held.
    """
    findings: list[Finding] = []
    for summary in local:
        if summary.read_at_commit is not None and not is_on_line(summary.read_at_commit):
            message = f"read_at_commit {summary.read_at_commit} is not a merged commit on the default branch's first-parent line"
            findings.append(Finding("READ_AT_COMMIT", summary.path, message))
        for reference in summary.references:
            if reference.workspace_uuid is None and reference.record_uuid in local_uuids:
                findings.extend(_reference_findings(summary, reference, is_on_line, declared_by_change))
    return findings


def has_read_points(local: list[RecordSummary]) -> bool:
    return any(
        summary.read_at_commit or any(ref.read_at_commit or ref.read_after_change_uuid for ref in summary.references) for summary in local
    )


def unchecked_findings(local: list[RecordSummary], reason: str) -> list[Finding]:
    return [
        Finding("READ_AT_UNCHECKED", summary.path, f"read points not checked: {reason}") for summary in local if has_read_points([summary])
    ]


def declarations_in_tree(
    declarations: Mapping[str, frozenset[str]], merged: Callable[[str], frozenset[str] | None]
) -> Callable[[str], frozenset[str] | None]:
    """What a Change declares: its record in the working tree (the same request), else as it reached the line."""
    return lambda change_uuid: declarations[change_uuid] if change_uuid in declarations else merged(change_uuid)
