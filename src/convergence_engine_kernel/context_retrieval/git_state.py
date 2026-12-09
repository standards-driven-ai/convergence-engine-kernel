"""What git says about a repository's files: the commit checked out, each tracked file's blob, and what differs.

Each function runs one git command; None means git could not answer (not a repository, no commits, an unknown commit).
"""

import subprocess
from pathlib import Path


def _git(root: Path, *arguments: str) -> str | None:
    completed = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=False)
    return completed.stdout if completed.returncode == 0 else None


def _entries(output: str | None) -> list[str]:
    return [entry for entry in (output or "").split("\0") if entry]


def head_commit(root: Path) -> str | None:
    output = _git(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    return output.strip() if output else None


def commit_exists(root: Path, commit: str) -> bool:
    return _git(root, "cat-file", "-e", f"{commit}^{{commit}}") is not None


def is_repository(root: Path) -> bool:
    return _git(root, "rev-parse", "--git-dir") is not None


def tracked_blobs(root: Path, paths: list[str] | None = None) -> dict[str, str] | None:
    """Each tracked file's blob ID as staged (`git ls-files -s`), for every file or only those named."""
    output = _git(root, "ls-files", "-s", "-z", "--", *(paths or []))
    if output is None:
        return None
    blobs = {}
    for entry in _entries(output):
        meta, _, path = entry.partition("\t")
        parts = meta.split()
        if len(parts) >= 2 and parts[0] != "160000":  # a submodule is not a file
            blobs[path] = parts[1]
    return blobs


def listed_files(root: Path, pattern: str) -> list[str] | None:
    """Tracked and untracked, not ignored, files matching a pathspec glob."""
    output = _git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", pattern)
    return None if output is None else _entries(output)


def untracked_files(root: Path) -> list[str] | None:
    output = _git(root, "ls-files", "-z", "--others", "--exclude-standard")
    return None if output is None else _entries(output)


def dirty_paths(root: Path) -> set[str] | None:
    """Every path whose working copy differs from the commit: modified, staged, deleted, unmerged or untracked."""
    output = _git(root, "status", "--porcelain=v2", "-z", "--untracked-files=all", "--no-renames")
    if output is None:
        return None
    found = set()
    for entry in _entries(output):
        if entry.startswith("? "):
            found.add(entry[2:])
        elif entry.startswith(("1 ", "u ")):
            found.add(entry.split(" ", 8 if entry.startswith("1 ") else 10)[-1])
    return found


def changed_between(root: Path, earlier: str, later: str) -> list[str] | None:
    return None if (output := _git(root, "diff", "--name-only", "-z", "--no-renames", earlier, later)) is None else _entries(output)


def renamed_paths(root: Path, since: str | None = None) -> list[tuple[str, str]]:
    """(old path, new path) for every rename in the history (after `since`, when given), oldest first; empty outside git."""
    revisions = [f"{since}..HEAD"] if since else []
    entries = _entries(_git(root, "log", "--reverse", "-M", "--diff-filter=R", "--name-status", "--format=", "-z", *revisions))
    pairs = []
    index = 0
    while index < len(entries):
        if entries[index].startswith("R") and index + 2 < len(entries):
            pairs.append((entries[index + 1], entries[index + 2]))
            index += 3
        else:
            index += 1
    return pairs
