"""Finding another workspace on this machine, listing one in this machine's workspace directory, and reading a
workspace's members and grants from its default branch.

Effects: reads and writes this machine's workspace directory and runs git in the named workspace. A workspace that is
absent, or that is not the workspace its UUID names, is reported as unresolved, never guessed at.
"""

import subprocess
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import exclusive_lock, replace_atomically
from convergence_engine_kernel.discovery.manifest import STANDARD_MODULES_DIRECTORY, is_standard_module_manifest
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.git_repository import WORKING_TREE, default_branch, file_at, git
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.kernel_data import KERNEL_DISTRIBUTION
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE
from convergence_engine_kernel.record_fields import is_text
from convergence_engine_kernel.record_kinds import ENGINE_IDENTITY_FILE, SLUG_PATTERN
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

WORKSPACE_IDENTITY_FILE = "workspace.yaml"
WORKSPACE_FIELDS = ("workspace_uuid", "workspace_slug", "workspace_name")
MEMBERS_AND_GRANTS_DIRECTORIES = ("members", "grants")
PROJECT_FILE = "pyproject.toml"


def is_workspace(*, holds_workspace_identity: bool, workspace_identity_file: str | None) -> bool:
    """Whether a repository is a workspace: it holds `workspace.yaml` at its root, or its lint settings name its identity
    file (`lint.workspace_identity_file`). The kernel, the standards repository and the engines, the steward among them,
    are not."""
    return holds_workspace_identity or workspace_identity_file is not None


def members_and_grants_govern(
    *, holds_workspace_identity: bool, workspace_identity_file: str | None, members_and_grants_workspace_uuid: str | None
) -> bool:
    """Whether members and grants govern a repository: it is a workspace, or names the workspace that holds them
    (`lint.members_and_grants_workspace_uuid`). Where they do not, no grant is resolved, and the repository is an official
    one only when it also declares itself one (`is_official_repository`)."""
    workspace = is_workspace(holds_workspace_identity=holds_workspace_identity, workspace_identity_file=workspace_identity_file)
    return workspace or members_and_grants_workspace_uuid is not None


def official_identity_in(paths: Iterable[str], root_project: str | None) -> bool:
    """Whether a repository declares itself the kernel, an engine or a standards repository, by the file each already
    carries: the kernel its root `pyproject.toml`, naming the project `convergence-engine-kernel`; an engine its identity
    file, `engine.yaml`, at the root; a standards repository a standard module's manifest under `standard-modules/`.
    `paths` are the repository's files at its root and under `standard-modules/`; `root_project` is its root
    `pyproject.toml`, when it has one. A project file that does not parse declares nothing."""
    listed = set(paths)
    if ENGINE_IDENTITY_FILE in listed or any(is_standard_module_manifest(path) for path in listed):
        return True
    try:
        project = tomllib.loads(root_project).get("project") if root_project is not None else None
    except tomllib.TOMLDecodeError:
        return False
    return isinstance(project, dict) and project.get("name") == KERNEL_DISTRIBUTION


def official_identity_at(root: Path, revision: str) -> bool:
    """`official_identity_in` over the repository's files at `revision`, or on disk for the working tree."""
    if revision == WORKING_TREE:
        modules = root / STANDARD_MODULES_DIRECTORY
        manifests = [path.relative_to(root).as_posix() for path in modules.rglob(MANIFEST_FILE)] if modules.is_dir() else []
        engine = [ENGINE_IDENTITY_FILE] if (root / ENGINE_IDENTITY_FILE).is_file() else []
        project_file = root / PROJECT_FILE
        project = project_file.read_text(encoding="utf-8") if project_file.is_file() else None
        return official_identity_in([*engine, *manifests], project)
    listed = git(root, "ls-tree", "-r", "--name-only", revision, "--", ENGINE_IDENTITY_FILE, STANDARD_MODULES_DIRECTORY)
    return official_identity_in(listed.splitlines(), file_at(root, revision, PROJECT_FILE))


def is_official_repository(
    *,
    holds_official_identity: bool,
    holds_workspace_identity: bool,
    workspace_identity_file: str | None,
    members_and_grants_workspace_uuid: str | None,
) -> bool:
    """The one test of an official repository: it declares itself the kernel, an engine or a standards repository
    (`official_identity_in`), and members and grants do not govern it. Its marks name no grant, a group's removal of a
    guard is passed over, and its content is framework content (guideline:members-and-grants § Where Members and Grants
    Are Read, 1). A repository that is neither official nor governed gets the stricter side of each."""
    governed = members_and_grants_govern(
        holds_workspace_identity=holds_workspace_identity,
        workspace_identity_file=workspace_identity_file,
        members_and_grants_workspace_uuid=members_and_grants_workspace_uuid,
    )
    return holds_official_identity and not governed


def is_group_workspace(
    *, holds_workspace_identity: bool, workspace_identity_file: str | None, members_and_grants_workspace_uuid: str | None
) -> bool:
    """Whether a repository is a group workspace: a workspace naming no other as the one holding its members and grants."""
    workspace = is_workspace(holds_workspace_identity=holds_workspace_identity, workspace_identity_file=workspace_identity_file)
    return workspace and members_and_grants_workspace_uuid is None


def parse_workspace_directory(raw: Any, source: str) -> dict[str, Path]:
    """`workspaces: [{workspace_uuid, path}]`, each path absolute; MalformedRecord naming what is wrong."""
    entries = raw.get("workspaces") if isinstance(raw, dict) and set(raw) == {"workspaces"} else None
    if not isinstance(entries, list):
        raise MalformedRecord(f"{source}: holds exactly `workspaces`, a list of {{workspace_uuid, path}}")
    found: dict[str, Path] = {}
    for position, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or set(entry) != {"workspace_uuid", "path"}:
            raise MalformedRecord(f"{source}: workspace {position} holds exactly workspace_uuid and path")
        if uuid_version(entry["workspace_uuid"]) != 4 or entry["workspace_uuid"] in found:
            raise MalformedRecord(f"{source}: workspace {position} has a version 4 UUID listed once")
        path = Path(str(entry["path"])).expanduser()
        if not path.is_absolute():
            raise MalformedRecord(f"{source}: workspace {position}'s path is absolute")
        found[entry["workspace_uuid"]] = path
    return found


def read_workspace_directory(path: Path) -> dict[str, Path]:
    """The workspaces this machine knows; none when the file is absent."""
    if not path.is_file():
        return {}
    try:
        raw = load_yaml(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise MalformedRecord(f"{path} does not parse: {str(error).splitlines()[0]}") from error
    return parse_workspace_directory(raw, str(path))


def workspace_identity_problems(identity: Any) -> list[str]:
    """What is wrong with a workspace identity file (WORKSPACE_IDENTITY)."""
    if not isinstance(identity, dict) or list(identity) != list(WORKSPACE_FIELDS):
        return [f"holds {', '.join(WORKSPACE_FIELDS)}, in that order"]
    problems = []
    if uuid_version(identity["workspace_uuid"]) != 4:
        problems.append("workspace_uuid is a lowercase version 4 UUID minted by engine-record")
    if not isinstance(identity["workspace_slug"], str) or not SLUG_PATTERN.match(identity["workspace_slug"]):
        problems.append("workspace_slug is lowercase words joined by hyphens")
    if not is_text(identity["workspace_name"]):
        problems.append("workspace_name is one line of text")
    return problems


@dataclass(frozen=True)
class WorkspaceRecords:
    """The member and grant files of a workspace's default branch, or why they could not be read."""

    texts: tuple[tuple[str, str], ...] = ()
    unresolved: str | None = None


def _identity_uuid(text: str | None) -> str | None:
    try:
        identity = load_yaml(text) if text is not None else None
    except YAMLError:
        return None
    return identity.get("workspace_uuid") if isinstance(identity, dict) and not workspace_identity_problems(identity) else None


@dataclass(frozen=True)
class LocatedWorkspace:
    """A workspace on this machine and its default branch, or why it could not be found."""

    root: Path | None = None
    branch: str | None = None
    unresolved: str | None = None


def locate_workspace(workspace_uuid: str, directory: dict[str, Path]) -> LocatedWorkspace:
    """The workspace the directory names, on its default branch, once its identity file names the same UUID there."""
    root = directory.get(workspace_uuid)
    if root is None or not root.is_dir():
        return LocatedWorkspace(unresolved=f"workspace {workspace_uuid} is not in this machine's workspace directory")
    branch = default_branch(root)
    if branch is None:
        return LocatedWorkspace(unresolved=f"workspace {workspace_uuid} at {root} has no default branch")
    if _identity_uuid(file_at(root, branch, WORKSPACE_IDENTITY_FILE)) != workspace_uuid:
        return LocatedWorkspace(unresolved=f"{root} is not workspace {workspace_uuid} on {branch} ({WORKSPACE_IDENTITY_FILE})")
    return LocatedWorkspace(root=root, branch=branch)


def read_workspace_records(workspace_uuid: str, directory: dict[str, Path]) -> WorkspaceRecords:
    located = locate_workspace(workspace_uuid, directory)
    if located.root is None or located.branch is None:
        return WorkspaceRecords(unresolved=located.unresolved)
    return records_at(located.root, located.branch, f"workspace {workspace_uuid}")


def records_at(root: Path, revision: str, label: str) -> WorkspaceRecords:
    """The member and grant files of a repository at a revision, as committed there."""
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-r", "--name-only", revision, "--", *MEMBERS_AND_GRANTS_DIRECTORIES],
        capture_output=True,
        text=True,
        check=False,
    )
    if listed.returncode != 0:
        return WorkspaceRecords(unresolved=f"{label}: git ls-tree failed: {listed.stderr.strip()}")
    texts = tuple(
        (name, text) for name in listed.stdout.splitlines() if name.endswith(".md") and (text := file_at(root, revision, name)) is not None
    )
    return WorkspaceRecords(texts=texts)


def workspace_uuid_at(checkout: Path) -> str:
    """The `workspace_uuid` a checkout's identity file holds on its default branch."""
    branch = default_branch(checkout)
    if branch is None:
        raise InvalidArgument(f"{checkout} is not a git checkout with a default branch")
    text = file_at(checkout, branch, WORKSPACE_IDENTITY_FILE)
    try:
        identity = load_yaml(text) if text is not None else None
    except YAMLError as error:
        raise MalformedRecord(f"{checkout}: {WORKSPACE_IDENTITY_FILE} on {branch} does not parse: {str(error).splitlines()[0]}") from error
    if identity is None or workspace_identity_problems(identity):
        raise InvalidArgument(f"{checkout} holds no valid {WORKSPACE_IDENTITY_FILE} on its default branch ({branch})")
    return str(identity["workspace_uuid"])


def _leading_comments(text: str) -> str:
    lines = text.splitlines(keepends=True)
    first_content = next((index for index, line in enumerate(lines) if not line.startswith("#")), len(lines))
    return "".join(lines[:first_content])


def register_workspace(workspace_uuid: str, checkout: Path, directory_file: Path) -> bool:
    """List a workspace in this machine's workspace directory, `directory_file` (`local.workspace_directory`); False when
    it is listed there already at that path. A workspace listed at another path is refused. The file keeps its leading
    comments, one entry per line beneath them."""
    with exclusive_lock(directory_file.parent):
        listed = read_workspace_directory(directory_file)
        if listed.get(workspace_uuid) == checkout:
            return False
        if workspace_uuid in listed:
            raise InvalidArgument(f"workspace {workspace_uuid} is listed in {directory_file} at {listed[workspace_uuid]}, not {checkout}")
        header = _leading_comments(directory_file.read_text(encoding="utf-8")) if directory_file.is_file() else ""
        entries = [{"workspace_uuid": uuid, "path": str(path)} for uuid, path in [*listed.items(), (workspace_uuid, checkout)]]
        lines = "".join(f"  - {yaml.safe_dump(entry, default_flow_style=True, sort_keys=False, width=1_000)}" for entry in entries)
        text = f"{header}workspaces:\n{lines}"
        parse_workspace_directory(load_yaml(text), str(directory_file))
        replace_atomically(directory_file, text)
    return True
