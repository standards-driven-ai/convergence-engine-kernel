"""Where a repository's settings are read from: its files at a revision, the kernel's defaults, the group workspace on
its default branch, the git-ignored local files and this machine's settings.

Effects: reads files from disk and through git, the machine's settings and its workspace directory, and the cached files
of the standard modules the repository's lock names (a project's lock in a project). The group workspace
is, in order: the one `lint.members_and_grants_workspace_uuid` names; the repository itself, when it is a workspace that
names no other; else the one this machine acts for, which no governing key is read through. A workspace that cannot be
found is reported, never guessed at; its layers are then empty.
"""

import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from convergence_engine_kernel.configuration.keys import ConfigurationKeys, kernel_configuration_keys
from convergence_engine_kernel.configuration.old_layout import OLD_FILE_NAMES, OLD_GROUP, OLD_LOCAL_FILE_NAMES, new_layout
from convergence_engine_kernel.configuration.resolution import (
    CONFIGURATION_DIRECTORY,
    ENGINE_MANAGED,
    LOCAL_DIRECTORY,
    PRESETS,
    CheckMark,
    Configuration,
    ConfigurationSources,
    Place,
    ReadFile,
    configuration_file,
)
from convergence_engine_kernel.errors import InvalidArgument, KernelError, MalformedRecord, ModulesNotSynced
from convergence_engine_kernel.git_repository import WORKING_TREE, file_at, main_checkout
from convergence_engine_kernel.grants.workspaces import (
    WORKSPACE_IDENTITY_FILE,
    WorkspaceRecords,
    is_group_workspace,
    is_official_repository,
    is_workspace,
    locate_workspace,
    members_and_grants_govern,
    official_identity_at,
    read_workspace_directory,
    read_workspace_records,
)
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.machine_settings import locate_machine_group_workspace, read_machine_settings_at
from convergence_engine_kernel.migrations.steps import MIGRATE_COMMAND
from convergence_engine_kernel.modules.cache import module_directory
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE, is_module_relative_path
from convergence_engine_kernel.modules.selection import LOCK_FILE, parse_lock
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

KERNEL_DEFAULTS_DIRECTORY = "configuration-defaults"
GROUP_WORKSPACE_KEY = "members_and_grants_workspace_uuid"
WORKSPACE_IDENTITY_FILE_KEY = "workspace_identity_file"


class OldConfigurationLayout(MalformedRecord):
    """The repository still holds configuration files of the layout before `.engine-configuration/`; `engine-migrate` moves them."""


def _parsed(text: str | None, where: str) -> Mapping[str, Any] | None:
    if text is None:
        return None
    try:
        parsed = load_yaml(text)
    except YAMLError as error:
        raise MalformedRecord(f"{where} does not parse: {str(error).splitlines()[0]}") from error
    if parsed is not None and not isinstance(parsed, Mapping):
        raise MalformedRecord(f"{where} is a mapping")
    return parsed


def reader_at(root: Path, revision: str = WORKING_TREE) -> ReadFile:
    """A repository's files as committed at `revision`, or as on disk for the working tree."""
    return lambda relative: _parsed(
        file_at(root, revision, relative), f"{relative} at {revision[:12]}" if revision != WORKING_TREE else relative
    )


def directory_reader(directory: Path) -> ReadFile:
    """The files of a directory on disk, outside any revision: the kernel's defaults, a local file, a standard module."""

    def read(relative: str) -> Mapping[str, Any] | None:
        path = directory / relative
        return _parsed(path.read_text(encoding="utf-8"), str(path)) if path.is_file() else None

    return read


def kernel_defaults() -> ReadFile:
    return directory_reader(kernel_data_root() / KERNEL_DEFAULTS_DIRECTORY)


def kernel_defaults_by_section() -> Callable[[str], Mapping[str, Any]]:
    read = kernel_defaults()
    return lambda section: read(f"{section}.yaml") or {}


def _paths_at(root: Path, revision: str, under: str) -> list[str]:
    if revision == WORKING_TREE:
        base = root / under
        return sorted(path.relative_to(root).as_posix() for path in base.rglob("*") if path.is_file()) if base.is_dir() else []
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-r", "--name-only", revision, "--", under], capture_output=True, text=True, check=False
    )
    return listed.stdout.splitlines() if listed.returncode == 0 else []


def _presets(paths: Sequence[str]) -> tuple[str, ...]:
    prefix = f"{CONFIGURATION_DIRECTORY}/{PRESETS}/"
    return tuple(sorted({path[len(prefix) :].split("/", 1)[0] for path in paths if path.startswith(prefix) and path.count("/") >= 3}))


def place_at(root: Path, revision: str, label: str) -> Place:
    return Place(label, reader_at(root, revision), _presets(_paths_at(root, revision, CONFIGURATION_DIRECTORY)))


def old_layout_files_at(root: Path) -> list[str]:
    """The old layout's committed files at the repository's root; its git-ignored local ones are read through the move."""
    return sorted(name for name in OLD_FILE_NAMES if name not in OLD_LOCAL_FILE_NAMES and (root / name).is_file())


def refuse_old_layout(root: Path) -> None:
    """Fail loud, never read defaults silently, while the repository holds the old layout's files."""
    found = old_layout_files_at(root)
    if found:
        raise OldConfigurationLayout(
            f"{root} holds its configuration in the layout before {CONFIGURATION_DIRECTORY}/ ({', '.join(found)}); "
            f"move it with `{MIGRATE_COMMAND}`"
        )


def _old_group_place(root: Path, revision: str, label: str, keys: ConfigurationKeys) -> Place | None:
    """A group workspace still in the old layout, read through the move (`guideline:configuration` § Moving to the
    Configuration Directory); None when it holds no old group file either."""
    old_files: dict[str, Any] = {}
    for path in _paths_at(root, revision, "."):
        if PurePosixPath(path).name == OLD_GROUP:
            old_files[path] = _parsed(file_at(root, revision, path), f"{path} at {revision}")
    if not old_files:
        return None
    files = new_layout(old_files, keys, kernel_defaults_by_section(), drop_refused_member_values=True)
    return Place(f"{label}, in the old layout", lambda relative: files.get(relative))


def _local_reader(directory: Path, keys: ConfigurationKeys) -> ReadFile:
    """One checkout's local files. Its git-ignored files of the old layout are read as the new layout says them until it
    moves them: a pull request carries no git-ignored file, so the move cannot reach another checkout's
    (`guideline:configuration` § Moving to the Configuration Directory)."""
    read = directory_reader(directory)
    old = {
        name: _parsed((directory / name).read_text(encoding="utf-8"), str(directory / name))
        for name in OLD_LOCAL_FILE_NAMES
        if (directory / name).is_file()
    }
    if not old:
        return read
    translated = new_layout(old, keys, kernel_defaults_by_section())
    clashing = sorted(relative for relative in translated if (directory / relative).is_file())
    if clashing:
        raise OldConfigurationLayout(
            f"{directory} holds both {', '.join(sorted(old))} and {', '.join(clashing)}; move them with `{MIGRATE_COMMAND}`"
        )
    return lambda relative: translated[relative] if relative in translated else read(relative)


def local_readers(root: Path, keys: ConfigurationKeys | None = None) -> tuple[tuple[str, ReadFile], ...]:
    """The git-ignored local files: the main checkout's, which every worktree shares, then a linked worktree's own."""
    try:
        checkout = main_checkout(root)
    except KernelError:
        checkout = root
    directories = dict.fromkeys(directory.resolve() for directory in (checkout, root))
    return tuple((str(directory), _local_reader(directory, keys or kernel_configuration_keys())) for directory in directories)


def _engine_value(read: ReadFile, section: str, key: str) -> Any:
    found = read(configuration_file(ENGINE_MANAGED, section)) or {}
    return found.get(key)


def workspace_directory_file(root: Path | None) -> Path:
    """This machine's workspace directory: `local.workspace_directory` in the repository's local files, else the kernel's
    default (`registry:configuration-keys` § local)."""
    named: Any = None
    for _label, read in local_readers(root) if root is not None else ():
        named = (read(configuration_file(LOCAL_DIRECTORY, "local")) or {}).get("workspace_directory", named)
    if named is None:
        named = (kernel_defaults()("local.yaml") or {}).get("workspace_directory")
    if not isinstance(named, str) or not named:
        raise MalformedRecord("local.workspace_directory is the path of this machine's workspace directory")
    return Path(named).expanduser()


def locked_modules(root: Path, revision: str = WORKING_TREE, project: str | None = None) -> tuple[tuple[str, ReadFile], ...]:
    """The configuration folder of each standard module the lock in force names that declares one (`provides.configuration`), by
    module slug, read from the cache: a project's lock when it has one, else the root's. A locked module missing from the
    cache stops the read, naming `engine-module sync`."""
    for relative in ([f"{project}/{LOCK_FILE}"] if project else []) + [LOCK_FILE]:
        text = file_at(root, revision, relative)
        if text is None:
            continue
        lock = parse_lock(_parsed(text, relative), relative)
        found = []
        for entry in sorted(lock.modules, key=lambda locked: locked.module_slug):
            directory = module_directory(root, entry.module_uuid, entry.commit)
            if not directory.is_dir():
                raise ModulesNotSynced(f"{entry.module_slug} is locked but not in the cache; run `engine-module sync`")
            folder = _declared_configuration(directory, entry.module_slug)
            if folder is not None:
                found.append((f"standard module {entry.module_slug}", directory_reader(directory / folder)))
        return tuple(found)
    return ()


def _declared_configuration(directory: Path, module_slug: str) -> str | None:
    """The configuration folder a cached standard module's manifest declares; MalformedRecord when the manifest is unreadable."""
    manifest = directory / MANIFEST_FILE
    try:
        raw = load_yaml(manifest.read_text(encoding="utf-8"))
    except (OSError, YAMLError) as error:
        raise MalformedRecord(f"standard module {module_slug}: {MANIFEST_FILE} cannot be read: {str(error).splitlines()[0]}") from error
    provides = raw.get("provides") if isinstance(raw, dict) else None
    folder = provides.get("configuration") if isinstance(provides, dict) else None
    if folder is not None and not is_module_relative_path(folder):
        raise MalformedRecord(f"standard module {module_slug}: provides.configuration is the path of its configuration folder")
    return folder


@dataclass(frozen=True)
class GroupWorkspace:
    place: Place | None
    through_machine: bool
    unresolved: str | None


def _group_workspace(root: Path, repository: ReadFile, workspace: bool, directory: Path, keys: ConfigurationKeys) -> GroupWorkspace:

    named = _engine_value(repository, "lint", GROUP_WORKSPACE_KEY)
    if named is None and workspace:
        # Its own group workspace: its group-managed/ is read where the repository is read, as any repository's own files
        # are, so a change's own settings count; a governing key still takes the stricter of the base and the change.
        return GroupWorkspace(None, False, None)
    located = locate_workspace(str(named), read_workspace_directory(directory)) if named else locate_machine_group_workspace(directory)
    if located.root is None or located.branch is None:
        return GroupWorkspace(None, named is None, located.unresolved)
    place = place_at(located.root, located.branch, "the group workspace")
    if not place.presets and not _paths_at(located.root, located.branch, CONFIGURATION_DIRECTORY):
        place = _old_group_place(located.root, located.branch, "the group workspace", keys) or place
    return GroupWorkspace(place, named is None and not workspace, None)


def group_workspace_checkout(root: Path) -> Path:
    """The checkout of the group workspace whose settings apply at `root`: the repository itself when it is a workspace
    naming no other, else the one it names, else the one this machine acts for. Refused, saying why, when none is found."""
    read = reader_at(root)
    named = _engine_value(read, "lint", GROUP_WORKSPACE_KEY)
    if is_group_workspace(
        holds_workspace_identity=(root / WORKSPACE_IDENTITY_FILE).is_file(),
        workspace_identity_file=_engine_value(read, "lint", WORKSPACE_IDENTITY_FILE_KEY),
        members_and_grants_workspace_uuid=named,
    ):
        return root
    directory = workspace_directory_file(root)
    located = locate_workspace(str(named), read_workspace_directory(directory)) if named else locate_machine_group_workspace(directory)
    if located.root is None:
        raise InvalidArgument(f"the group workspace was not found: {located.unresolved}")
    return located.root


def _machine_values(machine: Any) -> dict[str, Any]:
    values = {"group_workspace_uuid": machine.group_workspace_uuid, "host_uuid": machine.host_uuid}
    return {key: value for key, value in values.items() if value is not None}


def configuration_sources(
    root: Path,
    revision: str = WORKING_TREE,
    *,
    project: str | None = None,
    modules: Sequence[tuple[str, Path]] | None = None,
    keys: ConfigurationKeys | None = None,
    check_mark: CheckMark | None = None,
) -> ConfigurationSources:
    """What a repository's settings are read from. The working tree refuses the old layout; a revision in it holds no
    settings of its own, so its strictest defaults apply. Local files and the machine count only for the working tree.
    `modules`, given, stands in for the configuration folders of the standard modules the lock names."""
    keys = keys or kernel_configuration_keys()
    working = revision == WORKING_TREE
    if working:
        refuse_old_layout(root)
    repository = place_at(root, revision, "this repository")
    holds_identity = (root / WORKSPACE_IDENTITY_FILE).is_file() if working else file_at(root, revision, WORKSPACE_IDENTITY_FILE) is not None
    identity_file = _engine_value(repository.read, "lint", WORKSPACE_IDENTITY_FILE_KEY)
    named = _engine_value(repository.read, "lint", GROUP_WORKSPACE_KEY)
    workspace = is_workspace(holds_workspace_identity=holds_identity, workspace_identity_file=identity_file)
    directory = workspace_directory_file(root if working else None)
    group = _group_workspace(root, repository.read, workspace, directory, keys)
    machine = read_machine_settings_at(directory) if working else None
    return ConfigurationSources(
        kernel=kernel_defaults(),
        repository=repository,
        is_group_workspace=is_group_workspace(
            holds_workspace_identity=holds_identity, workspace_identity_file=identity_file, members_and_grants_workspace_uuid=named
        ),
        group=group.place,
        group_found_through_machine=group.through_machine,
        unresolved=group.unresolved,
        project=project,
        modules=locked_modules(root, revision, project)
        if modules is None
        else tuple((label, directory_reader(path)) for label, path in modules),
        local=local_readers(root, keys) if working else (),
        machine=_machine_values(machine) if machine is not None else None,
        members_and_grants_govern=members_and_grants_govern(
            holds_workspace_identity=holds_identity, workspace_identity_file=identity_file, members_and_grants_workspace_uuid=named
        ),
        is_official_repository=is_official_repository(
            holds_official_identity=official_identity_at(root, revision),
            holds_workspace_identity=holds_identity,
            workspace_identity_file=identity_file,
            members_and_grants_workspace_uuid=named,
        ),
        check_mark=check_mark,
    )


def read_configuration(
    root: Path,
    revision: str = WORKING_TREE,
    *,
    member_uuid: str | None = None,
    project: str | None = None,
    modules: Sequence[tuple[str, Path]] | None = None,
    keys: ConfigurationKeys | None = None,
    check_mark: CheckMark | None = None,
) -> Configuration:
    """A repository's settings, for a member when one is named: the Python front every tool reads through
    (`guideline:configuration` § Reading a Setting)."""
    if member_uuid is not None and not isinstance(member_uuid, str):
        raise InvalidArgument("member_uuid is a string")
    keys = keys or kernel_configuration_keys()
    if check_mark is None:
        from convergence_engine_kernel.configuration.permissions import grant_mark_checker

        check_mark = grant_mark_checker(root, revision)
    sources = configuration_sources(root, revision, project=project, modules=modules, keys=keys, check_mark=check_mark)
    return Configuration(sources, keys, member_uuid)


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
