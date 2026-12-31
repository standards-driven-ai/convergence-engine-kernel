"""One person's settings in the git-ignored `.engine-harness.local.yaml` (registry:configuration-keys): the models their
plan or provider lacks, and the workspace an official repository's delegate briefs are kept in.

The main checkout's file is read, then a worktree's own, which adds to it (a list) or replaces it (a single value). The
file is git-ignored in every repository the kernel scaffolds, so nothing in it is committed: a workspace named here is
never named by the repository (guideline:members-and-grants § Where Members and Grants Are Read).

Effects: reads the files and asks git for the main checkout.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from convergence_engine_kernel.errors import KernelError, MalformedDocument
from convergence_engine_kernel.harness.installations import LOCAL_CONFIG_FILE
from convergence_engine_kernel.harness.model_grades import UNAVAILABLE_MODELS_KEY
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.review.git import main_checkout
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

DELEGATE_BRIEFS_WORKSPACE_KEY = "delegate_briefs_workspace_uuid"
LOCAL_KEYS = (UNAVAILABLE_MODELS_KEY, DELEGATE_BRIEFS_WORKSPACE_KEY)


def local_config_paths(root: Path) -> list[Path]:
    """The person's local files: the main checkout's, then a worktree's own."""
    try:
        checkout = main_checkout(root)
    except KernelError:  # not a git repository: only its own file
        checkout = root
    directories = dict.fromkeys(directory.resolve() for directory in (checkout, root))
    return [directory / LOCAL_CONFIG_FILE for directory in directories]


def local_settings(root: Path) -> list[tuple[Path, Mapping[str, Any]]]:
    """Each local file that exists, with what it sets, in reading order; MalformedRecord where one does not parse or
    holds a key not listed."""
    found: list[tuple[Path, Mapping[str, Any]]] = []
    for path in local_config_paths(root):
        try:
            raw = load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else None
        except YAMLError as error:
            raise MalformedDocument(f"{path} does not parse: {str(error).splitlines()[0]}") from error
        if raw is None:
            continue
        if not isinstance(raw, Mapping) or set(raw) - set(LOCAL_KEYS):
            raise MalformedDocument(f"{path} holds only {', '.join(LOCAL_KEYS)}")
        found.append((path, raw))
    return found


def delegate_briefs_workspace_uuid(root: Path) -> str | None:
    """The workspace, by its `workspace_uuid`, where this person keeps the briefs of delegates working in an official
    repository; None where no local file sets it. The last file setting it wins."""
    chosen = None
    for path, settings in local_settings(root):
        if DELEGATE_BRIEFS_WORKSPACE_KEY not in settings:
            continue
        value = settings[DELEGATE_BRIEFS_WORKSPACE_KEY]
        if uuid_version(value) != 4:
            raise MalformedDocument(f"{path}: {DELEGATE_BRIEFS_WORKSPACE_KEY} is a workspace's version 4 workspace_uuid")
        chosen = str(value)
    return chosen
