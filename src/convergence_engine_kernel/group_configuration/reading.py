"""Reading the group's configuration for a repository: the kernel's options, and the group workspace's files as merged
on its default branch.

Effects: reads the kernel's registries, the repository's lint configuration, this machine's workspace directory, and
the group workspace through git. The group workspace is the one that holds the repository's members and grants: the one
`.engine-lint.yaml` names in `members_and_grants_workspace_uuid`, else the repository itself. A workspace that cannot be
found is reported, never guessed at, and its settings are then the registry's defaults.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.configuration_cascade import ReadConfiguration
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.grants.workspaces import (
    LocatedWorkspace,
    locate_workspace,
    read_workspace_directory,
    workspace_directory_file,
)
from convergence_engine_kernel.group_configuration.options import Option, parse_options
from convergence_engine_kernel.group_configuration.settings import GroupConfiguration
from convergence_engine_kernel.kernel_data import kernel_data_root, read_vocabulary
from convergence_engine_kernel.lint.config import CONFIG_FILE
from convergence_engine_kernel.lint.configuration_checks import CONFIGURATION_KEYS_REGISTRY
from convergence_engine_kernel.review.git import default_branch, file_at
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

TIERS_REGISTRY = "configuration-option-tiers"


def kernel_options() -> dict[str, Option]:
    """The kernel's options of `group-configuration.yaml`, from its registry."""
    text = (kernel_data_root() / CONFIGURATION_KEYS_REGISTRY).read_text(encoding="utf-8")
    return parse_options(text, read_vocabulary(TIERS_REGISTRY))


def _lint_settings(root: Path) -> Mapping[str, Any]:
    path = root / CONFIG_FILE
    if not path.is_file():
        return {}
    try:
        raw = load_yaml(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise MalformedRecord(f"{CONFIG_FILE} does not parse: {str(error).splitlines()[0]}") from error
    return raw if isinstance(raw, Mapping) else {}


def personal_data_permitted(root: Path) -> bool:
    """Whether the repository may hold personal data (`personal_data_permitted` in `.engine-lint.yaml`, false when unset)."""
    return _lint_settings(root).get("personal_data_permitted") is True


def holds_its_own_members_and_grants(root: Path) -> bool:
    """Whether the repository is its own group workspace: its lint configuration names no other."""
    return _lint_settings(root).get("members_and_grants_workspace_uuid") is None


def locate_group_workspace(root: Path) -> LocatedWorkspace:
    """The workspace holding the repository's members and grants, on its default branch."""
    workspace_uuid = _lint_settings(root).get("members_and_grants_workspace_uuid")
    if workspace_uuid is None:
        branch = default_branch(root)
        if branch is None:
            return LocatedWorkspace(unresolved=f"{root} holds its own members and grants but has no default branch")
        return LocatedWorkspace(root=root, branch=branch)
    return locate_workspace(str(workspace_uuid), read_workspace_directory(workspace_directory_file()))


def committed_reader(root: Path, revision: str) -> ReadConfiguration:
    """Reads a configuration file as committed at a revision: its mapping, or None when it does not exist there."""

    def read(relative: str) -> Mapping[str, Any] | None:
        text = file_at(root, revision, relative)
        if text is None:
            return None
        try:
            parsed = load_yaml(text)
        except YAMLError as error:
            raise MalformedRecord(f"{relative} on {revision} does not parse: {str(error).splitlines()[0]}") from error
        if parsed is not None and not isinstance(parsed, Mapping):
            raise MalformedRecord(f"{relative} on {revision} is a mapping")
        return parsed

    return read


@dataclass(frozen=True)
class GroupSettings:
    """The group's configuration for a repository, or why only the defaults apply."""

    configuration: GroupConfiguration
    unresolved: str | None  # why the group workspace could not be read; its settings are then the defaults


def read_group_settings(root: Path, options: Mapping[str, Option] | None = None) -> GroupSettings:
    options = options if options is not None else kernel_options()
    located = locate_group_workspace(root)
    if located.root is None or located.branch is None:
        return GroupSettings(GroupConfiguration(options, lambda _relative: None), located.unresolved)
    return GroupSettings(GroupConfiguration(options, committed_reader(located.root, located.branch)), None)
