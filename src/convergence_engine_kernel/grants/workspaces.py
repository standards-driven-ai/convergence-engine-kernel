"""Finding another workspace on this machine, listing one in this machine's workspace directory, and reading a
workspace's members and grants from its default branch.

Effects: reads and writes this machine's workspace directory and runs git in the named workspace. A workspace that is
absent, or that is not the workspace its UUID names, is reported as unresolved, never guessed at.
"""

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import exclusive_lock, replace_atomically
from convergence_engine_kernel.document_kinds import SLUG_PATTERN
from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.checks import is_text
from convergence_engine_kernel.review.git import default_branch, file_at
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

WORKSPACE_DIRECTORY_VARIABLE = "ENGINE_WORKSPACE_DIRECTORY"
DEFAULT_WORKSPACE_DIRECTORY = Path("~/.config/convergence-engine/workspaces.yaml")
WORKSPACE_IDENTITY_FILE = "workspace.yaml"
WORKSPACE_FIELDS = ("workspace_uuid", "workspace_slug", "workspace_name")
MEMBERS_AND_GRANTS_DIRECTORIES = ("members", "grants")


def workspace_directory_file() -> Path:
    """This machine's workspace directory: the file the environment names, else the default."""
    named = os.environ.get(WORKSPACE_DIRECTORY_VARIABLE)
    return Path(named).expanduser() if named else DEFAULT_WORKSPACE_DIRECTORY.expanduser()


def parse_workspace_directory(raw: Any, source: str) -> dict[str, Path]:
    """`workspaces: [{workspace_uuid, path}]`, each path absolute; MalformedRecord naming what is wrong."""
    entries = raw.get("workspaces") if isinstance(raw, dict) and set(raw) == {"workspaces"} else None
    if not isinstance(entries, list):
        raise MalformedDocument(f"{source}: holds exactly `workspaces`, a list of {{workspace_uuid, path}}")
    found: dict[str, Path] = {}
    for position, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or set(entry) != {"workspace_uuid", "path"}:
            raise MalformedDocument(f"{source}: workspace {position} holds exactly workspace_uuid and path")
        if uuid_version(entry["workspace_uuid"]) != 4 or entry["workspace_uuid"] in found:
            raise MalformedDocument(f"{source}: workspace {position} has a version 4 UUID listed once")
        path = Path(str(entry["path"])).expanduser()
        if not path.is_absolute():
            raise MalformedDocument(f"{source}: workspace {position}'s path is absolute")
        found[entry["workspace_uuid"]] = path
    return found


def read_workspace_directory(path: Path) -> dict[str, Path]:
    """The workspaces this machine knows; none when the file is absent."""
    if not path.is_file():
        return {}
    try:
        raw = load_yaml(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise MalformedDocument(f"{path} does not parse: {str(error).splitlines()[0]}") from error
    return parse_workspace_directory(raw, str(path))


def workspace_identity_problems(identity: Any) -> list[str]:
    """What is wrong with a workspace identity file (WORKSPACE_IDENTITY)."""
    if not isinstance(identity, dict) or list(identity) != list(WORKSPACE_FIELDS):
        return [f"holds {', '.join(WORKSPACE_FIELDS)}, in that order"]
    problems = []
    if uuid_version(identity["workspace_uuid"]) != 4:
        problems.append("workspace_uuid is a lowercase version 4 UUID minted by engine-document")
    if not isinstance(identity["workspace_slug"], str) or not SLUG_PATTERN.match(identity["workspace_slug"]):
        problems.append("workspace_slug is lowercase words joined by hyphens")
    if not is_text(identity["workspace_name"]):
        problems.append("workspace_name is one line of text")
    return problems


@dataclass(frozen=True)
class WorkspaceDocuments:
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


def read_workspace_documents(workspace_uuid: str, directory: dict[str, Path]) -> WorkspaceDocuments:
    located = locate_workspace(workspace_uuid, directory)
    if located.root is None or located.branch is None:
        return WorkspaceDocuments(unresolved=located.unresolved)
    return documents_at(located.root, located.branch, f"workspace {workspace_uuid}")


def documents_at(root: Path, revision: str, label: str) -> WorkspaceDocuments:
    """The member and grant files of a repository at a revision, as committed there."""
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-r", "--name-only", revision, "--", *MEMBERS_AND_GRANTS_DIRECTORIES],
        capture_output=True,
        text=True,
        check=False,
    )
    if listed.returncode != 0:
        return WorkspaceDocuments(unresolved=f"{label}: git ls-tree failed: {listed.stderr.strip()}")
    texts = tuple(
        (name, text) for name in listed.stdout.splitlines() if name.endswith(".md") and (text := file_at(root, revision, name)) is not None
    )
    return WorkspaceDocuments(texts=texts)


def workspace_uuid_at(checkout: Path) -> str:
    """The `workspace_uuid` a checkout's identity file holds on its default branch."""
    branch = default_branch(checkout)
    if branch is None:
        raise InvalidArgument(f"{checkout} is not a git checkout with a default branch")
    text = file_at(checkout, branch, WORKSPACE_IDENTITY_FILE)
    try:
        identity = load_yaml(text) if text is not None else None
    except YAMLError as error:
        raise MalformedDocument(
            f"{checkout}: {WORKSPACE_IDENTITY_FILE} on {branch} does not parse: {str(error).splitlines()[0]}"
        ) from error
    if identity is None or workspace_identity_problems(identity):
        raise InvalidArgument(f"{checkout} holds no valid {WORKSPACE_IDENTITY_FILE} on its default branch ({branch})")
    return str(identity["workspace_uuid"])


def _leading_comments(text: str) -> str:
    lines = text.splitlines(keepends=True)
    first_content = next((index for index, line in enumerate(lines) if not line.startswith("#")), len(lines))
    return "".join(lines[:first_content])


def register_workspace(workspace_uuid: str, checkout: Path) -> bool:
    """List a workspace in this machine's workspace directory; False when it is listed there already at that path. A
    workspace listed at another path is refused. The file keeps its leading comments, one entry per line beneath them."""
    directory_file = workspace_directory_file()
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
