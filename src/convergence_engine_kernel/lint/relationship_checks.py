"""Pure checks on how later sealed records relate to earlier ones (decision:2026-11-26-later-documents-relate-to-earlier-ones).

Lint on a branch treats the branch's marks as they will be once merged: a marked record counts as having been in force.
"""

from collections import defaultdict
from collections.abc import Iterable

from convergence_engine_kernel.document_kinds import RELATIONSHIP_FIELDS
from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.repository_checks import target_findings
from convergence_engine_kernel.standings import ENDED_STANDINGS, SealedRecord, compute_standings

_ENDING_FIELDS = ("supersedes", "retires")
# A repository disagrees with a record in a standard module it selects by an override record of its own, never by ending it.
_OVERRIDING_FIELDS = ("supersedes", "revises", "retires")


def _edges(summary: DocumentSummary) -> list[tuple[str, str]]:
    return [(name, target) for name in RELATIONSHIP_FIELDS for target in getattr(summary.relationships, name)]


def check_relation_targets(local: list[DocumentSummary], by_uuid: dict[str, DocumentSummary]) -> list[Finding]:
    """Each target is a sealed record in this repository or the pinned kernel, cited correctly, and decided no later."""
    findings: list[Finding] = []
    for summary in local:
        for reference in summary.references:
            if reference.field not in RELATIONSHIP_FIELDS:
                continue
            target = by_uuid.get(reference.document_uuid)
            if reference.workspace_uuid is not None or target is None or not target.sealed:
                findings.append(
                    Finding(
                        "RELATION_TARGET",
                        summary.path,
                        f"{reference.field}: {reference.document_kind} {reference.document_uuid} must be a sealed record in this "
                        "repository or the pinned kernel",
                    )
                )
                continue
            if reference.field in _OVERRIDING_FIELDS and target.selected_module_slug is not None:
                findings.append(
                    Finding(
                        "RELATION_TARGET",
                        summary.path,
                        f"{reference.field}: {target.cited_as}:{target.slug} sits in the selected standard module "
                        f"{target.selected_module_slug}; a "
                        "repository never supersedes, revises or retires a record in a standard module it selects, and writes an override "
                        "record of its own instead",
                    )
                )
                continue
            findings.extend(
                target_findings(summary, reference.field, reference.document_kind, reference.document_title, reference.section, target)
            )
            if summary.decided_on and target.decided_on and target.decided_on > summary.decided_on:
                findings.append(
                    Finding(
                        "RELATION_ORDER",
                        summary.path,
                        f"{reference.field}: {target.cited_as}:{target.slug} was decided on {target.decided_on}, after this record",
                    )
                )
    return findings


def check_acyclic(documents: list[DocumentSummary]) -> list[Finding]:
    """No record relates, through any chain of relationships, back to itself."""
    graph = {summary.document_uuid: [target for _, target in _edges(summary)] for summary in documents}
    path_of = {summary.document_uuid: summary.path for summary in documents}
    state: dict[str, int] = {}  # 1 while on the current walk, 2 once finished
    on_cycle: set[str] = set()
    for start in sorted(graph):
        if start in state:
            continue
        stack: list[tuple[str, int]] = [(start, 0)]
        walk: list[str] = []
        while stack:
            node, position = stack.pop()
            if position == 0:
                state[node] = 1
                walk.append(node)
            successors = graph.get(node, [])
            if position < len(successors):
                stack.append((node, position + 1))
                successor = successors[position]
                if state.get(successor) == 1:
                    on_cycle.update(walk[walk.index(successor) :])
                elif successor not in state and successor in graph:
                    stack.append((successor, 0))
            else:
                state[node] = 2
                walk.pop()
    return [
        Finding("RELATION_ACYCLIC", path_of[document_uuid], "is on a cycle of relationships; a later record relates only to earlier ones")
        for document_uuid in sorted(on_cycle, key=lambda found: path_of[found])
        if document_uuid in path_of
    ]


def check_one_successor(local: list[DocumentSummary], by_uuid: dict[str, DocumentSummary]) -> list[Finding]:
    """At most one record supersedes or retires any record."""
    enders: dict[str, list[str]] = defaultdict(list)
    for summary in local:
        for name in _ENDING_FIELDS:
            for target in getattr(summary.relationships, name):
                enders[target].append(summary.path)
    findings = []
    for target, paths in sorted(enders.items()):
        if len(paths) > 1:
            label = f"{by_uuid[target].cited_as}:{by_uuid[target].slug}" if target in by_uuid else target
            findings.append(
                Finding("ONE_SUCCESSOR", paths[0], f"{label} is superseded or retired by more than one record: {', '.join(paths)}")
            )
    return findings


def check_not_already_ended(local: list[DocumentSummary], documents: list[DocumentSummary]) -> list[Finding]:
    """Nothing relates to a record that a marked record had already ended, on an earlier date, before it."""
    ended_by: dict[str, list[DocumentSummary]] = defaultdict(list)
    for summary in documents:
        if summary.in_force_once_merged:
            for name in _ENDING_FIELDS:
                for target in getattr(summary.relationships, name):
                    ended_by[target].append(summary)
    findings = []
    for summary in local:
        for name, target in _edges(summary):
            if name == "carries_forward" or summary.decided_on is None:
                continue
            earlier = [
                ender
                for ender in ended_by.get(target, [])
                if ender.document_uuid != summary.document_uuid and ender.decided_on is not None and ender.decided_on < summary.decided_on
            ]
            if earlier:
                findings.append(
                    Finding(
                        "RELATION_ENDED", summary.path, f"{name}: {target} was already ended by {earlier[0].cited_as}:{earlier[0].slug}"
                    )
                )
    return findings


def _sealed(documents: Iterable[DocumentSummary]) -> list[SealedRecord]:
    return [
        SealedRecord(document_uuid=summary.document_uuid, ratified=summary.in_force_once_merged, relationships=summary.relationships)
        for summary in documents
    ]


def check_supersession_accounted(local: list[DocumentSummary], documents: list[DocumentSummary]) -> list[Finding]:
    """A supersession lists every in-force reviser and extender of what it supersedes, in supersedes or carries_forward;
    and it carries forward only such records."""
    standings = compute_standings(_sealed(summary for summary in documents if summary.sealed))
    modifiers: dict[str, list[DocumentSummary]] = defaultdict(list)
    for summary in documents:
        for target in summary.relationships.revises + summary.relationships.extends:
            modifiers[target].append(summary)
    findings = []
    for summary in local:
        superseded = summary.relationships.supersedes
        accounted = set(superseded) | set(summary.relationships.carries_forward)
        eligible: set[str] = set()
        for target in superseded:
            for modifier in modifiers.get(target, []):
                eligible.add(modifier.document_uuid)
                in_force = modifier.in_force_once_merged and standings[modifier.document_uuid].standing not in ENDED_STANDINGS
                if in_force and modifier.document_uuid != summary.document_uuid and modifier.document_uuid not in accounted:
                    findings.append(
                        Finding(
                            "SUPERSESSION_ACCOUNTED",
                            summary.path,
                            f"{modifier.cited_as}:{modifier.slug} revises or extends a record this supersedes; list it in supersedes "
                            "or carries_forward",
                        )
                    )
        for carried in summary.relationships.carries_forward:
            if carried not in eligible:
                findings.append(
                    Finding(
                        "SUPERSESSION_ACCOUNTED", summary.path, f"carries_forward: {carried} revises or extends nothing this supersedes"
                    )
                )
    return findings


def check_relationships(
    local: list[DocumentSummary], installed: list[DocumentSummary], by_uuid: dict[str, DocumentSummary]
) -> list[Finding]:
    documents = [*local, *installed]
    local_paths = {summary.path for summary in local}
    return (
        check_relation_targets(local, by_uuid)
        + [finding for finding in check_acyclic(documents) if finding.path in local_paths]
        + check_one_successor(local, by_uuid)
        + check_not_already_ended(local, documents)
        + check_supersession_accounted(local, documents)
    )
