"""The paths each Change's commits changed, read once from the history HEAD reaches: where squash merging is off, a
Change stores no paths, and git gives them."""

from pathlib import Path

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.versions.history import CHANGE_TRAILER


def paths_named_in_history(root: Path) -> dict[str, frozenset[str]]:
    """Each Change a commit reachable from HEAD names alone, with every path those commits changed; empty outside git or
    before the first commit."""
    if git.resolve(root, "HEAD") is None:
        return {}
    try:
        commits = git.commits_of(root, "HEAD", "--no-merges", "--extended-regexp", f"--grep=^{CHANGE_TRAILER}:")
    except KernelError:
        return {}
    found: dict[str, set[str]] = {}
    for commit in commits:
        if len(commit.change_uuids) == 1:
            found.setdefault(commit.change_uuids[0], set()).update(commit.paths)
    return {change_uuid: frozenset(paths) for change_uuid, paths in found.items()}
