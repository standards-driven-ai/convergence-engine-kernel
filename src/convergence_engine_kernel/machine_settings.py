"""This machine's kernel settings: which group workspace the machine acts for, and the host UUID that names the machine
in the records its engines write.

They live in `machine.yaml`, beside this machine's workspace directory (`workspaces.yaml`), and in no repository: an
engine repository never names a workspace (`guideline:members-and-grants` § Where Members and Grants Are Read). The group
workspace is named by its `workspace_uuid` and found through the workspace directory; the host UUID is minted once, as a
random version 4 UUID, so it says nothing about the machine or its owner.

Effects: reads and writes `machine.yaml`, and reads the workspace directory and the named workspace through git. A
setting that is absent or names nothing this machine can find is refused with what to run, never guessed at.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import exclusive_lock, replace_atomically
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.grants.workspaces import (
    LocatedWorkspace,
    WorkspaceRecords,
    locate_workspace,
    read_workspace_directory,
    records_at,
    workspace_directory_file,
)
from convergence_engine_kernel.identity import mint_standing_uuid, uuid_version
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

MACHINE_SETTINGS_FILE = "machine.yaml"
GROUP_WORKSPACE_KEY = "group_workspace_uuid"
HOST_KEY = "host_uuid"
MACHINE_SETTINGS_KEYS = (GROUP_WORKSPACE_KEY, HOST_KEY)
SET_GROUP_WORKSPACE_COMMAND = "engine-config machine set-group-workspace <the workspace's checkout or workspace_uuid>"
MINT_HOST_COMMAND = "engine-config machine mint-host-uuid"
_FILE_HEADER = (
    "# This machine's kernel settings, written by `engine-config machine`; never committed to any repository. Every key:\n"
    "# registry:configuration-keys § machine.yaml.\n"
)


class MachineSettingMissing(InvalidArgument):
    """This machine lacks a setting the caller needs; the message names the command that writes it."""


@dataclass(frozen=True, slots=True)
class MachineSettings:
    group_workspace_uuid: str | None
    host_uuid: str | None


def machine_settings_file() -> Path:
    """`machine.yaml`, in the directory that holds this machine's workspace directory."""
    return workspace_directory_file().parent / MACHINE_SETTINGS_FILE


def parse_machine_settings(raw: Any, source: str) -> MachineSettings:
    """A mapping of the known keys, each a lowercase version 4 UUID; MalformedRecord naming every problem."""
    if raw is None:
        return MachineSettings(None, None)
    if not isinstance(raw, dict):
        raise MalformedRecord(f"{source} holds a mapping of {', '.join(MACHINE_SETTINGS_KEYS)}")
    problems = [f"`{key}` is not a machine setting" for key in raw if key not in MACHINE_SETTINGS_KEYS]
    problems += [f"{key} is a lowercase version 4 UUID" for key in MACHINE_SETTINGS_KEYS if key in raw and uuid_version(raw[key]) != 4]
    if problems:
        raise MalformedRecord(f"{source}: {'; '.join(problems)} (registry:configuration-keys § {MACHINE_SETTINGS_FILE})")
    return MachineSettings(raw.get(GROUP_WORKSPACE_KEY), raw.get(HOST_KEY))


def read_machine_settings() -> MachineSettings:
    """This machine's settings; none set when the file is absent."""
    path = machine_settings_file()
    if not path.is_file():
        return MachineSettings(None, None)
    try:
        raw = load_yaml(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise MalformedRecord(f"{path} does not parse: {str(error).splitlines()[0]}") from error
    return parse_machine_settings(raw, str(path))


def _write(path: Path, settings: MachineSettings) -> None:
    values = {GROUP_WORKSPACE_KEY: settings.group_workspace_uuid, HOST_KEY: settings.host_uuid}
    replace_atomically(path, _FILE_HEADER + yaml.safe_dump({key: value for key, value in values.items() if value}, sort_keys=False))


def locate_machine_group_workspace() -> LocatedWorkspace:
    """The group workspace this machine acts for, on its default branch, or why it cannot be found and what to run."""
    workspace_uuid = read_machine_settings().group_workspace_uuid
    if workspace_uuid is None:
        return LocatedWorkspace(
            unresolved=f"this machine names no group workspace in {machine_settings_file()}: run `{SET_GROUP_WORKSPACE_COMMAND}`"
        )
    located = locate_workspace(workspace_uuid, read_workspace_directory(workspace_directory_file()))
    if located.unresolved is not None:
        return LocatedWorkspace(unresolved=f"{located.unresolved}: run `{SET_GROUP_WORKSPACE_COMMAND}`")
    return located


def machine_group_workspace() -> LocatedWorkspace:
    """The group workspace this machine acts for, found; refused, naming what to run, when it is not named or not found."""
    located = locate_machine_group_workspace()
    if located.root is None or located.branch is None:
        raise MachineSettingMissing(f"the group workspace cannot be found: {located.unresolved}")
    return located


def machine_group_records() -> WorkspaceRecords:
    """The member and grant files of the group workspace this machine acts for, as merged on its default branch; unresolved,
    naming what to run, when the workspace is not named, not found or not readable."""
    located = locate_machine_group_workspace()
    if located.root is None or located.branch is None:
        return WorkspaceRecords(unresolved=f"the group workspace cannot be found: {located.unresolved}")
    records = records_at(located.root, located.branch, f"the group workspace at {located.root}")
    if records.unresolved is not None:
        return WorkspaceRecords(unresolved=f"{records.unresolved}: repair the checkout, or run `{SET_GROUP_WORKSPACE_COMMAND}`")
    return records


def set_group_workspace(workspace_uuid: str) -> MachineSettings:
    """Name the group workspace this machine acts for, once the workspace directory finds it; mint the host UUID too when
    the machine has none. Returns the settings written."""
    if uuid_version(workspace_uuid) != 4:
        raise InvalidArgument(f"`{workspace_uuid}` is not a workspace_uuid (a lowercase version 4 UUID)")
    located = locate_workspace(workspace_uuid, read_workspace_directory(workspace_directory_file()))
    if located.root is None:
        raise InvalidArgument(f"{located.unresolved}: name it by its checkout to list it there")
    path = machine_settings_file()
    with exclusive_lock(path.parent):
        current = read_machine_settings()
        settings = MachineSettings(workspace_uuid, current.host_uuid or mint_standing_uuid())
        _write(path, settings)
    return settings


def mint_host_uuid() -> str:
    """This machine's host UUID, minted and written the first time; the same UUID on every later call."""
    path = machine_settings_file()
    with exclusive_lock(path.parent):
        current = read_machine_settings()
        if current.host_uuid is not None:
            return current.host_uuid
        minted = mint_standing_uuid()
        _write(path, MachineSettings(current.group_workspace_uuid, minted))
    return minted


def host_uuid() -> str:
    """This machine's host UUID, for a record that names the host that wrote it; refused, naming what to run, when none
    has been minted."""
    found = read_machine_settings().host_uuid
    if found is None:
        raise MachineSettingMissing(f"this machine has no host_uuid in {machine_settings_file()}: run `{MINT_HOST_COMMAND}`")
    return found
