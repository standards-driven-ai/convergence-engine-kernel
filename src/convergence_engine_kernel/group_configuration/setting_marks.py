"""Whether the member's mark that turns on a setting is entitled by its grant (guideline:members-and-grants).

The mark's form is the reader's to check; here its grant is read, from the workspace it names or else from the group
workspace as merged on its default branch, and the chain behind it is followed, each time the setting is read, so a
retired or expired grant turns the setting off. A mark naming no grant stands on its form, as every mark does where no
grants govern. Effects: reads the members and grants through git and this machine's workspace directory.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from convergence_engine_kernel.grants.chain import chain_problems, grants_and_members
from convergence_engine_kernel.grants.documents import GrantVocabularies, read_members_and_grants
from convergence_engine_kernel.grants.model import mark_from_fields
from convergence_engine_kernel.grants.workspaces import documents_at
from convergence_engine_kernel.lint.checks import mark_problems, ratification_mark


def setting_mark_problems(workspace_root: Path, branch: str, raw: Mapping[str, Any]) -> list[str]:
    """What keeps a setting's mark from entitling it; empty when it does."""
    from convergence_engine_kernel.document_kinds import kernel_kinds
    from convergence_engine_kernel.lint.grant_checks import machine_workspace_reader
    from convergence_engine_kernel.lint.runner import kernel_vocabularies

    problems = mark_problems(dict(raw), None)
    if problems:
        return problems
    mark = ratification_mark(dict(raw))
    if mark.grant is None:
        return []
    workspace_uuid = mark.grant.get("workspace_uuid")
    found = (
        documents_at(workspace_root, branch, "the group workspace")
        if workspace_uuid is None
        else machine_workspace_reader()(str(workspace_uuid))
    )
    if found.unresolved is not None:
        return [f"its grant cannot be checked: {found.unresolved}"]
    kinds = kernel_kinds()
    vocabularies = GrantVocabularies.of(kernel_vocabularies(kinds))
    fields = {"member_uuid": mark.member_uuid, "capability": mark.capability, "grant": mark.grant, "covered_as": mark.covered_as}
    return chain_problems(
        mark_from_fields(fields, mark.ratified_on), grants_and_members(*read_members_and_grants(found.texts, kinds, vocabularies))
    )
