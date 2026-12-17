"""Pure checks on the version each citation names: a merged version, a pending one, or a merged commit read at.

A read-at commit is on the default branch's first-parent line, so it names a state already merged; a branch commit is
refused, because a later squash or rebase of that branch would leave it naming nothing. A version is `v{n}`, a number
the record has had, or `v{base}+{tag}`, the version a Change makes before it merges, named by the end of its UUID
(guideline:versioning § Citations). A pending version is reported until `engine-versions number-citations` writes its
number; one whose Change is nowhere to be found, abandoned or not merged, is refused.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.lint.checks import RecordReference, RecordSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.versions.version_form import MergedVersion, PendingVersion, changes_named, parsed_version

NUMBER_COMMAND = "engine-versions number-citations"


@dataclass(frozen=True)
class VersionLookup:
    """What the version index and the working tree say about a record's versions."""

    current_number: Callable[[str], int]  # a record's newest number on the default branch
    merged_changes: Callable[[str], Mapping[str, int]]  # each merged Change covering a record, to the number it left
    open_changes: Callable[[str], frozenset[str]]  # each Change in the working tree, not yet merged, covering a record


def _version_findings(summary: RecordSummary, reference: RecordReference, label: str, lookup: VersionLookup) -> list[Finding]:
    version = parsed_version(reference.version)
    if isinstance(version, MergedVersion):
        newest = lookup.current_number(reference.record_uuid)
        if version.number > newest:
            return [Finding("CITATION_VERSION", summary.path, f"{label}: it has no version {version.number}; v{newest} is its newest")]
        return []
    if not isinstance(version, PendingVersion):
        return []  # the form is the reference object check's
    merged = lookup.merged_changes(reference.record_uuid)
    named_merged = changes_named(version.tag, merged)
    named_open = changes_named(version.tag, lookup.open_changes(reference.record_uuid) - set(merged))
    if len(named_merged) + len(named_open) > 1:
        message = f"{label}: tag {version.tag} names several Changes covering it ({', '.join(named_merged + named_open)}); lengthen it"
        return [Finding("CITATION_VERSION", summary.path, message)]
    if named_merged:
        number = merged[named_merged[0]]
        message = f"{label}: Change {named_merged[0]} has merged, so {version} is v{number}; `{NUMBER_COMMAND}` writes it"
        return [Finding("CITATION_PENDING", summary.path, message)]
    if named_open:
        message = f"{label}: {version} is pending until Change {named_open[0]} merges; then `{NUMBER_COMMAND}` writes its number"
        return [Finding("CITATION_PENDING", summary.path, message)]
    message = (
        f"{label}: no Change whose UUID ends {version.tag} covers it, here or merged: the Change was abandoned or has not merged, "
        "so the version names nothing"
    )
    return [Finding("CITATION_UNRESOLVED", summary.path, message)]


def _reference_findings(
    summary: RecordSummary, reference: RecordReference, is_on_line: Callable[[str], bool], lookup: VersionLookup
) -> list[Finding]:
    label = f"{reference.field}: {reference.record_title}"
    if reference.version is not None:
        return _version_findings(summary, reference, label, lookup)
    commit = reference.read_at_commit or summary.read_at_commit
    if commit is not None and not is_on_line(commit):
        message = (
            f"{label}: {commit} is not a merged commit on the default branch's first-parent line; cite one that is, never a branch commit"
        )
        return [Finding("READ_AT_COMMIT", summary.path, message)]
    return []


def check_read_points(
    local: list[RecordSummary], local_uuids: frozenset[str], is_on_line: Callable[[str], bool], lookup: VersionLookup
) -> list[Finding]:
    """Every citation of a record this repository holds names a version it has had, a pending version whose Change is
    here or merged, or a merged commit.

    A record held elsewhere (another workspace, the pinned kernel) is checked where it is held.
    """
    findings: list[Finding] = []
    for summary in local:
        if summary.read_at_commit is not None and not is_on_line(summary.read_at_commit):
            message = f"read_at_commit {summary.read_at_commit} is not a merged commit on the default branch's first-parent line"
            findings.append(Finding("READ_AT_COMMIT", summary.path, message))
        for reference in summary.references:
            if reference.workspace_uuid is None and reference.record_uuid in local_uuids:
                findings.extend(_reference_findings(summary, reference, is_on_line, lookup))
    return findings


def has_read_points(local: list[RecordSummary]) -> bool:
    return any(summary.read_at_commit or any(ref.read_at_commit or ref.version for ref in summary.references) for summary in local)


def unchecked_findings(local: list[RecordSummary], reason: str) -> list[Finding]:
    return [
        Finding("READ_AT_UNCHECKED", summary.path, f"read points not checked: {reason}") for summary in local if has_read_points([summary])
    ]
