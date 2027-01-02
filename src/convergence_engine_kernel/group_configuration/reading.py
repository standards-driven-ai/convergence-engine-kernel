"""Reading the group's configuration for a repository: the kernel's options, and the group workspace's files as merged
on its default branch.

Effects: reads the kernel's registries, the repository's lint configuration, this machine's settings and workspace
directory, and the group workspace through git. The group workspace is, in order: the one `.engine-lint.yaml` names in
`members_and_grants_workspace_uuid`; the repository itself, when it is a workspace that names no other (it holds
`workspace.yaml`); else the one this machine acts for (`machine.yaml`), so an engine acting for a group reads that group's
settings wherever it runs; an official repository names none and works with none present. A workspace that cannot be
found is reported, never guessed at, and its settings are then the registry's defaults.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.configuration_cascade import ReadConfiguration
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.grants.workspaces import (
    WORKSPACE_IDENTITY_FILE,
    LocatedWorkspace,
    locate_workspace,
    read_workspace_directory,
    workspace_directory_file,
)
from convergence_engine_kernel.group_configuration.options import Option, parse_options
from convergence_engine_kernel.group_configuration.settings import GroupConfiguration
from convergence_engine_kernel.harness.local_settings import DELEGATE_BRIEFS_WORKSPACE_KEY, delegate_briefs_workspace_uuid
from convergence_engine_kernel.kernel_data import kernel_data_root, read_vocabulary
from convergence_engine_kernel.lint.config import CONFIG_FILE
from convergence_engine_kernel.lint.configuration_checks import CONFIGURATION_KEYS_REGISTRY
from convergence_engine_kernel.machine_settings import locate_machine_group_workspace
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
        raise MalformedDocument(f"{CONFIG_FILE} does not parse: {str(error).splitlines()[0]}") from error
    return raw if isinstance(raw, Mapping) else {}


def personal_data_permitted(root: Path) -> bool:
    """Whether the repository may hold personal data (`personal_data_permitted` in `.engine-lint.yaml`, false when unset)."""
    return _lint_settings(root).get("personal_data_permitted") is True


def is_workspace_repository(root: Path) -> bool:
    """Whether the repository is a workspace (its `.engine-lint.yaml` names `workspace_identity_file`); the kernel, the
    standards repository, an engine and the steward are official repositories and are not."""
    return _lint_settings(root).get("workspace_identity_file") is not None


def forbidden_terms_of(root: Path) -> tuple[str, ...]:
    """The terms the repository's `.engine-lint.yaml` rules out (`forbidden_terms`), each as written there."""
    entries = _lint_settings(root).get("forbidden_terms") or []
    return tuple(str(entry["term"]) for entry in entries if isinstance(entry, Mapping) and isinstance(entry.get("term"), str))


# What a workspace records of a delegate's brief (registry:configuration-keys). An official repository reads no group's
# settings for what it stores (guideline:configuration § Group Configuration): it records a delegate's full brief only
# where the person's git-ignored local file names a workspace to keep it in, and none otherwise.
DELEGATE_BRIEF_KEY = "advanced.recording.delegate_brief"


def brief_recording_for(root: Path) -> str:
    """What a delegate's record holds of its brief here: in a workspace, the group's setting; in an official repository,
    `full-brief` where the person keeps its briefs in a workspace (`delegate_briefs_workspace_uuid` in
    `.engine-harness.local.yaml`), else `off`."""
    if not is_workspace_repository(root):
        return "full-brief" if delegate_briefs_workspace_uuid(root) is not None else "off"
    return str(read_group_settings(root).configuration.setting(DELEGATE_BRIEF_KEY).value)


def brief_store_root(root: Path) -> Path:
    """Where a delegate's full brief is stored, under `briefs/`: the repository itself in a workspace; in an official
    repository, the checkout of the workspace the person names, which must be listed in this machine's workspace
    directory and name the same `workspace_uuid` on its default branch. Refused, never guessed at, where it cannot be
    found."""
    if is_workspace_repository(root):
        return root
    workspace_uuid = delegate_briefs_workspace_uuid(root)
    if workspace_uuid is None:
        raise InvalidArgument("this repository records no delegate's brief: no workspace is named to keep it in")
    located = locate_workspace(workspace_uuid, read_workspace_directory(workspace_directory_file()))
    if located.root is None:
        raise InvalidArgument(f"{DELEGATE_BRIEFS_WORKSPACE_KEY} in .engine-harness.local.yaml: {located.unresolved}")
    return located.root


def is_its_own_group_workspace(root: Path) -> bool:
    """Whether the repository is its own group workspace: a workspace (it holds `workspace.yaml`) naming no other."""
    return (root / WORKSPACE_IDENTITY_FILE).is_file() and _lint_settings(root).get("members_and_grants_workspace_uuid") is None


def locate_group_workspace(root: Path) -> LocatedWorkspace:
    """The workspace holding the group's members, grants and configuration for this repository, on its default branch:
    the one its lint configuration names, else itself when it is a workspace, else the one this machine acts for."""
    workspace_uuid = _lint_settings(root).get("members_and_grants_workspace_uuid")
    if workspace_uuid is not None:
        return locate_workspace(str(workspace_uuid), read_workspace_directory(workspace_directory_file()))
    if not is_its_own_group_workspace(root):
        return locate_machine_group_workspace()
    branch = default_branch(root)
    if branch is None:
        return LocatedWorkspace(unresolved=f"{root} holds its own members and grants but has no default branch")
    return LocatedWorkspace(root=root, branch=branch)


def committed_reader(root: Path, revision: str) -> ReadConfiguration:
    """Reads a configuration file as committed at a revision: its mapping, or None when it does not exist there."""

    def read(relative: str) -> Mapping[str, Any] | None:
        text = file_at(root, revision, relative)
        if text is None:
            return None
        try:
            parsed = load_yaml(text)
        except YAMLError as error:
            raise MalformedDocument(f"{relative} on {revision} does not parse: {str(error).splitlines()[0]}") from error
        if parsed is not None and not isinstance(parsed, Mapping):
            raise MalformedDocument(f"{relative} on {revision} is a mapping")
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
