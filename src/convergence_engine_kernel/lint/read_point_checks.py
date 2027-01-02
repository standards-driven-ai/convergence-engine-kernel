"""Pure checks on the version each citation names (guideline:versioning § Citations).

A version is `v{n}`, a number the document has had, or `v{base}+{tag}`, the version a Change makes before it merges,
named by the end of its UUID. A pending version is reported until `engine-versions number-citations` writes its
number; one whose Change is nowhere to be found, abandoned or not merged, is refused on every branch, so nothing
unresolved reaches the default branch. The retired read point, `read_at_commit`, is refused until `engine-migrate`
turns it into a version.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.lint.checks import DocumentReference, DocumentSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.versions.version_form import MergedVersion, PendingVersion, changes_named, parsed_version

NUMBER_COMMAND = "engine-versions number-citations"


@dataclass(frozen=True)
class VersionLookup:
    """What the version index and the working tree say about a document's versions."""

    current_number: Callable[[str], int]  # a document's newest number on the default branch
    merged_changes: Callable[[str], Mapping[str, int]]  # each merged Change covering a document, to the number it left
    open_changes: Callable[[str], frozenset[str]]  # each Change in the working tree, not yet merged, covering a document


def _version_findings(summary: DocumentSummary, reference: DocumentReference, label: str, lookup: VersionLookup) -> list[Finding]:
    version = parsed_version(reference.version)
    if isinstance(version, MergedVersion):
        newest = lookup.current_number(reference.document_uuid)
        if version.number > newest:
            return [Finding("CITATION_VERSION", summary.path, f"{label}: it has no version {version.number}; v{newest} is its newest")]
        return []
    if not isinstance(version, PendingVersion):
        return []  # the form is the reference object check's
    merged = lookup.merged_changes(reference.document_uuid)
    named_merged = changes_named(version.tag, merged)
    named_open = changes_named(version.tag, lookup.open_changes(reference.document_uuid) - set(merged))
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


def retired_read_point_findings(local: list[DocumentSummary]) -> list[Finding]:
    """A result that still names one read-at commit for its citations: retired, so `engine-migrate` turns it into versions."""
    message = "read_at_commit is retired: each citation names the version it read in `version`; `engine-migrate` writes them"
    return [Finding("READ_AT_COMMIT", summary.path, message) for summary in local if summary.read_at_commit is not None]


def check_versions(local: list[DocumentSummary], local_uuids: frozenset[str], lookup: VersionLookup) -> list[Finding]:
    """Every citation of a document this repository holds names a version it has had, or a pending version whose Change
    is here or merged.

    A document held elsewhere (another workspace, the pinned kernel) is checked where it is held.
    """
    findings: list[Finding] = []
    for summary in local:
        for reference in summary.references:
            if reference.version is not None and reference.workspace_uuid is None and reference.document_uuid in local_uuids:
                findings.extend(_version_findings(summary, reference, f"{reference.field}: {reference.document_title}", lookup))
    return findings


def has_versions(local: list[DocumentSummary], local_uuids: frozenset[str]) -> bool:
    """Whether a citation names a version `check_versions` checks here: of a document this repository holds. A version of a
    document held elsewhere, such as a reviewer's guardrail in the pinned kernel, is checked where it is held."""
    return any(
        ref.version and ref.workspace_uuid is None and ref.document_uuid in local_uuids for summary in local for ref in summary.references
    )


def unchecked_findings(local: list[DocumentSummary], reason: str, local_uuids: frozenset[str]) -> list[Finding]:
    return [
        Finding("READ_AT_UNCHECKED", summary.path, f"citation versions not checked: {reason}")
        for summary in local
        if has_versions([summary], local_uuids)
    ]
