"""Checking the mark that turns on a setting that needs a grant (`guideline:configuration` § Permissions).

A key whose facts name a capability is turned on only as `{value, enabled_by}`, where `enabled_by` is a member's mark
naming the grant it was made under. The mark is checked against the grants each time the key is read, so a retired or
expired grant turns the key off. Effects: reads the members and grants of this repository at a revision, or of the
workspace the grant names, through this machine's workspace directory.
"""

from pathlib import Path
from typing import Any

from convergence_engine_kernel.configuration.keys import ConfigurationKey
from convergence_engine_kernel.configuration.resolution import CheckMark
from convergence_engine_kernel.configuration.sources import WorkspaceReader, machine_workspace_reader
from convergence_engine_kernel.git_repository import WORKING_TREE
from convergence_engine_kernel.grants.chain import chain_problems, grant_records
from convergence_engine_kernel.grants.model import mark_from_fields
from convergence_engine_kernel.grants.records import GrantVocabularies, read_members_and_grants
from convergence_engine_kernel.grants.workspaces import WorkspaceRecords, records_at
from convergence_engine_kernel.ratification_marks import RatificationMark, mark_problems, ratification_mark
from convergence_engine_kernel.record_kinds import kernel_kinds
from convergence_engine_kernel.vocabularies import kernel_vocabularies


def parsed_mark(raw: Any, capability: str) -> tuple[RatificationMark | None, list[str]]:
    """The mark as a value, or what is wrong with it: it must be well formed, hold `capability` and name a grant."""
    problems = mark_problems(raw, capability)
    if problems:
        return None, problems
    mark = ratification_mark(raw)
    if mark.grant is None:
        return None, [f"the mark names no grant; turning this on needs a grant holding `{capability}`"]
    return mark, []


def entitlement_problems(mark: RatificationMark, found: WorkspaceRecords) -> list[str]:
    """What keeps the mark's grant from entitling it, read against the members and grants `found`."""
    if found.unresolved is not None:
        return [f"its grant cannot be checked: {found.unresolved}"]
    kinds = kernel_kinds()
    vocabularies = GrantVocabularies.of(kernel_vocabularies(kinds))
    grant_mark = mark_from_fields(
        {"member_uuid": mark.member_uuid, "capability": mark.capability, "grant": mark.grant, "covered_as": mark.covered_as},
        mark.ratified_on,
    )
    return chain_problems(grant_mark, grant_records(*read_members_and_grants(found.texts, kinds, vocabularies)))


def records_for(root: Path, revision: str, mark: RatificationMark, read_workspace: WorkspaceReader) -> WorkspaceRecords:
    """The members and grants a mark's grant is read from: the workspace it names, else this repository at `revision`."""
    workspace_uuid = (mark.grant or {}).get("workspace_uuid")
    if workspace_uuid is not None:
        return read_workspace(str(workspace_uuid))
    return records_at(root, "HEAD" if revision == WORKING_TREE else revision, "this repository")


def grant_mark_checker(root: Path, revision: str, read_workspace: WorkspaceReader | None = None) -> CheckMark:
    """Checks a setting's `enabled_by` mark against the grants, at `revision` for this repository's own."""

    def check(setting: ConfigurationKey, raw: Any) -> list[str]:
        if setting.capability is None:
            return [f"`{setting.name}` is not turned on by a grant"]
        mark, problems = parsed_mark(raw, setting.capability)
        if mark is None:
            return problems
        return entitlement_problems(mark, records_for(root, revision, mark, read_workspace or machine_workspace_reader(root)))

    return check
