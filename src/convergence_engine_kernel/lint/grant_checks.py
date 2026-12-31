"""Lint's checks of members, grants and the grant chain behind every mark (guideline:members-and-grants).

The members and grants a mark relies on are this repository's own, or, for a grant named with `workspace_uuid`, those
on the default branch of the workspace that holds them, found through this machine's workspace directory.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from convergence_engine_kernel.grants.chain import GrantRecords, chain_problems, grant_problems, grant_records, root_problems
from convergence_engine_kernel.grants.coverage import record_coverage
from convergence_engine_kernel.grants.model import BOOTSTRAP_BASIS, LEFT_STATUS
from convergence_engine_kernel.grants.records import GrantVocabularies, fields_of, read_mark, read_members_and_grants
from convergence_engine_kernel.grants.workspaces import WorkspaceRecords, read_workspace_directory, read_workspace_records
from convergence_engine_kernel.lint.checks import RecordSummary, Vocabularies
from convergence_engine_kernel.lint.config import LintConfig
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.record_kinds import GRANT_KIND, MEMBER_KIND, RecordKinds
from convergence_engine_kernel.settings.sources import workspace_directory_file
from convergence_engine_kernel.statements.coverage import signing_key_problems

WorkspaceReader = Callable[[str], WorkspaceRecords]


def machine_workspace_reader(root: Path) -> WorkspaceReader:
    """Reads a workspace named in this machine's workspace directory, as `root`'s local settings name it; the directory
    is read once, on first use."""
    directory: dict[str, Path] | None = None

    def read(workspace_uuid: str) -> WorkspaceRecords:
        nonlocal directory
        if directory is None:
            directory = read_workspace_directory(workspace_directory_file(root))
        return read_workspace_records(workspace_uuid, directory)

    return read


@dataclass
class _Locations:
    """The members and grants of each location a mark may rely on, each read once."""

    local: GrantRecords
    kinds: RecordKinds
    vocabularies: GrantVocabularies
    read_workspace: WorkspaceReader
    read: dict[str, GrantRecords | str] = field(default_factory=dict)

    def of(self, workspace_uuid: str | None) -> GrantRecords | str:
        if workspace_uuid is None:
            return self.local
        if workspace_uuid not in self.read:
            found = self.read_workspace(workspace_uuid)
            if found.unresolved is not None:
                self.read[workspace_uuid] = found.unresolved
            else:
                grants, members = read_members_and_grants(found.texts, self.kinds, self.vocabularies)
                self.read[workspace_uuid] = grant_records(grants, members)
        return self.read[workspace_uuid]


def _shape_findings(
    summaries: Iterable[RecordSummary], texts: Callable[[str], str], config: LintConfig, vocabularies: GrantVocabularies
) -> list[Finding]:
    findings: list[Finding] = []
    for summary in summaries:
        fields = fields_of(texts(summary.path)) or {}
        if summary.kind_name == MEMBER_KIND:
            if config.members_and_grants_workspace_uuid is not None:
                findings.append(
                    Finding(
                        "MEMBER_DEFINED_ONCE",
                        summary.path,
                        "a member is defined once, in the workspace holding the members and grants, which this workspace names "
                        "in lint.members_and_grants_workspace_uuid; remove this copy and rely on that one",
                    )
                )
            if (fields.get("member_status") == LEFT_STATUS) != ("left_on" in fields):
                findings.append(
                    Finding("MEMBER_STATUS", summary.path, f"left_on is recorded exactly when member_status is `{LEFT_STATUS}`")
                )
            if "signing_keys" in fields:
                findings += [Finding("MEMBER_KEYS", summary.path, problem) for problem in signing_key_problems(fields["signing_keys"])]
            continue
        statements = fields.get("statements")
        findings += [Finding("GRANT_STATEMENTS", summary.path, problem) for problem in vocabularies.statement_problems(statements)]
        if statements == [] and "retires" not in fields:
            findings.append(Finding("GRANT_STATEMENTS", summary.path, "statements is empty only on a grant that retires others"))
        if config.grant_expiry_required and "expires_on" not in fields and fields.get("basis") != BOOTSTRAP_BASIS:
            findings.append(Finding("GRANT_EXPIRY", summary.path, "this domain requires every grant but a root to carry expires_on"))
    return findings


def _mark_findings(
    summary: RecordSummary,
    kinds: RecordKinds,
    config: LintConfig,
    locations: _Locations,
    engine_uuid: str | None,
    texts: Callable[[str], str],
    check_coverage: bool,
    module_slug_by_signed_kind: Mapping[str, str],
) -> list[Finding]:
    kind = kinds[summary.kind_name]
    mark = read_mark(summary.mark, kind.signed_by)
    if mark is None:
        return []
    findings = _capability_findings(summary, mark.capability, locations.vocabularies)
    if mark.grant_uuid is None:
        is_root = summary.kind_name == GRANT_KIND and (fields_of(texts(summary.path)) or {}).get("basis") == BOOTSTRAP_BASIS
        cutoff = config.grants_required_from_on
        if not is_root and cutoff is not None and mark.ratified_on >= cutoff:
            findings.append(Finding("GRANT_MISSING", summary.path, f"ratified on {mark.ratified_on}, on or after {cutoff}, with no grant"))
        return findings
    if summary.kind_name == GRANT_KIND:
        return findings  # a grant's own mark is checked as a link of its chain
    records = locations.of(mark.grant_workspace_uuid)
    if isinstance(records, str):
        return [*findings, Finding("GRANT_UNRESOLVED", summary.path, f"grants not checkable here: {records}")]
    problems = chain_problems(mark, records)
    findings += [Finding("GRANT_CHAIN", summary.path, f"ratified: {problem}") for problem in problems]
    if check_coverage and mark.covered_as is not None:
        fields = fields_of(texts(summary.path)) or {}
        coverage = record_coverage(kind.name, fields, engine_uuid, mark.capability, module_slug_by_signed_kind.get(kind.name))
        if isinstance(coverage, str):
            findings.append(Finding("GRANT_CHAIN", summary.path, f"ratified: {coverage}"))
        elif coverage != mark.covered_as:
            findings.append(
                Finding("GRANT_CHAIN", summary.path, f"ratified.covered_as must be the record's own facts, {coverage.as_mapping()}")
            )
    return findings


def _capability_findings(summary: RecordSummary, capability: str, vocabularies: GrantVocabularies) -> list[Finding]:
    if capability in vocabularies.capabilities:
        return []
    return [Finding("RATIFICATION_MARK", summary.path, f"ratified: capability `{capability}` is not in registry:capabilities")]


def _official_mark_findings(summary: RecordSummary, kinds: RecordKinds, vocabularies: GrantVocabularies) -> list[Finding]:
    """An official repository's mark names no grant and no workspace (guideline:members-and-grants § Where Members and
    Grants Are Read, 1); its capability is checked as anywhere else."""
    mark = read_mark(summary.mark, kinds[summary.kind_name].signed_by)
    if mark is None:
        return []
    findings = _capability_findings(summary, mark.capability, vocabularies)
    if mark.grant_uuid is not None or mark.grant_workspace_uuid is not None:
        findings.append(
            Finding(
                "GRANT_IN_OFFICIAL_REPOSITORY",
                summary.path,
                "ratified: an official repository's mark names no grant and no workspace, since members and grants do not"
                " govern here; ratify it again without --grant-uuid",
            )
        )
    return findings


def check_members_and_grants(
    local: list[RecordSummary],
    texts: Callable[[str], str],
    config: LintConfig,
    kinds: RecordKinds,
    vocabularies: Vocabularies,
    engine_uuid: str | None,
    changed: frozenset[str] | None,
    read_workspace: WorkspaceReader,
    module_slug_by_signed_kind: Mapping[str, str],
    members_and_grants_govern: bool,
) -> list[Finding]:
    """Every member and grant record's shape, every grant's chain, one root per domain, and every mark's grant.
    `module_slug_by_signed_kind` maps each signed kind a selected standard module declares to that module's slug, a fact a
    changed record's mark must record in its coverage. Where members and grants do not govern, no grant is resolved: a
    mark naming one is reported, and nothing else about grants is."""
    grant_vocabularies = GrantVocabularies.of(vocabularies)
    if not members_and_grants_govern:
        return [
            finding
            for summary in local
            if summary.mark is not None
            for finding in _official_mark_findings(summary, kinds, grant_vocabularies)
        ]
    held = [summary for summary in local if summary.kind_name in (GRANT_KIND, MEMBER_KIND)]
    grants, members = read_members_and_grants(((summary.path, texts(summary.path)) for summary in held), kinds, grant_vocabularies)
    locations = _Locations(grant_records(grants, members), kinds, grant_vocabularies, read_workspace)
    findings = _shape_findings(held, texts, config, grant_vocabularies)
    findings += [Finding("GRANT_ROOT", path, problem) for path, problem in root_problems(locations.local)]
    for grant in grants:
        findings += [Finding("GRANT_CHAIN", grant.path, problem) for problem in grant_problems(grant, locations.local)]
    for summary in local:
        if summary.mark is not None:
            check_coverage = changed is None or summary.path in changed
            findings += _mark_findings(summary, kinds, config, locations, engine_uuid, texts, check_coverage, module_slug_by_signed_kind)
    return findings
