"""No repository commits anything for finding a workspace, and only a workspace commits a workspace's content
(`guideline:configuration` § This Machine's Configuration, 6): WORKSPACE_PATH_TRACKED. A pointer committed to a shared repository
works only on the machine that wrote it, and it names private paths and workspaces to everyone who reads it. Pure: it
judges the paths git tracks or would commit, reading a file's text only to tell a workspace directory from another file of
that name.
"""

from collections.abc import Callable, Iterable
from fnmatch import fnmatch
from pathlib import PurePosixPath

from convergence_engine_kernel.configuration.resolution import CONFIGURATION_DIRECTORY, LOCAL_DIRECTORY
from convergence_engine_kernel.grants.workspaces import WORKSPACE_IDENTITY_FILE
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

CHECK_ID = "WORKSPACE_PATH_TRACKED"
LOCAL_SETTINGS_DIRECTORY = f"{CONFIGURATION_DIRECTORY}/{LOCAL_DIRECTORY}/"
# The layout before the configuration directory named a checkout's local files so, and an engine may still keep one so
# (`.engine-workspace.local.yaml`).
LOCAL_FILE_PATTERN = ".engine-*.local.yaml"
WORKSPACE_DIRECTORY_FILE = "workspaces.yaml"

LOCAL_FILE = (
    "is a checkout's local file, which says where this machine finds its workspaces; it is never committed: untrack it "
    "(`git rm --cached`) and keep it git-ignored"
)
WORKSPACE_CONTENT = "is a workspace's identity file; outside a workspace it is workspace content or a pointer to one, never committed"
WORKSPACE_DIRECTORY = (
    "lists where this machine's workspaces are; it belongs only in this machine's local configuration (`local.workspace_directory`)"
)
ENGINE_NAMES_A_WORKSPACE = (
    "an engine names no workspace (`lint.members_and_grants_workspace_uuid`): a workspace is found only through this machine's "
    "local, untracked configuration"
)


def _lists_workspaces(text: str) -> bool:
    try:
        parsed = load_yaml(text)
    except YAMLError:
        return False
    return isinstance(parsed, dict) and isinstance(parsed.get("workspaces"), list)


def check_workspace_paths(
    committed: Iterable[str], is_workspace: bool, read_text: Callable[[str], str], engine_names_workspace: str | None
) -> list[Finding]:
    """Every committed path that finds or holds a workspace. `committed` is what git tracks or would commit; in a workspace,
    its own identity file and workspace directory are its own. `engine_names_workspace` is the lint configuration file of an
    engine that names a workspace, else None."""
    findings = []
    for path in sorted(committed):
        name = PurePosixPath(path).name
        if path.startswith(LOCAL_SETTINGS_DIRECTORY) or fnmatch(name, LOCAL_FILE_PATTERN):
            findings.append(Finding(CHECK_ID, path, LOCAL_FILE))
        elif not is_workspace and name == WORKSPACE_IDENTITY_FILE:
            findings.append(Finding(CHECK_ID, path, WORKSPACE_CONTENT))
        elif not is_workspace and name == WORKSPACE_DIRECTORY_FILE and _lists_workspaces(read_text(path)):
            findings.append(Finding(CHECK_ID, path, WORKSPACE_DIRECTORY))
    if engine_names_workspace is not None:
        findings.append(Finding(CHECK_ID, engine_names_workspace, ENGINE_NAMES_A_WORKSPACE))
    return findings
