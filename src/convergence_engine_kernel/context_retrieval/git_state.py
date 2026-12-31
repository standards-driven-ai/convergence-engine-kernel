"""What git says about a repository's files: the commit checked out, each tracked file's blob, and what differs.

Each function runs one git command; None means git could not answer (not a repository, no commits, an unknown commit).
"""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.versions.history import RELEASE_TRAILER, REPAIR_TRAILER, path_trailer_format, path_trailers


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


def statuses_between(root: Path, earlier: str, later: str) -> list[tuple[str, str]] | None:
    """(status letter, path) for each file that differs between two commits, renames and copies told apart as their own
    letters; None when git cannot answer."""
    output = _git(root, "diff", "--name-status", "-z", "--find-renames", earlier, later)
    if output is None:
        return None
    entries, pairs = _entries(output), []
    while entries:
        status = entries.pop(0)
        if status[:1] in ("R", "C"):
            entries.pop(0)  # the old path; the new one follows
        pairs.append((status[:1], entries.pop(0)))
    return pairs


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


def is_ancestor(root: Path, earlier: str, later: str) -> bool:
    completed = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", earlier, later], capture_output=True, check=False)
    return completed.returncode == 0


COMMIT_MARK = "\x1e"
FIELD = "\x1f"


@dataclass(frozen=True)
class LoggedCommit:
    """One commit as `git log` gives it: its trailers' Change UUIDs, and each path it changed with git's status letters.

    A merge's paths are those that differ from every parent (`--diff-merges=dense-combined`): what the merge itself
    resolved, never what it brought in from the other side."""

    commit: str
    committed_at: int
    summary: str
    trailer_change_uuids: tuple[str, ...]
    paths: tuple[tuple[str, str], ...]  # (status letters, path)
    trailer_assumption_uuids: tuple[str, ...] = ()  # the Assumptions its `Relies-On-Assumption-UUID` trailers name
    repairs: tuple[tuple[str, str], ...] = ()  # (Assumption, path) its `Repairs-Assumption-Path` trailers name
    releases: tuple[tuple[str, str], ...] = ()  # (Assumption, path) its `Releases-Assumption-Path` trailers name


def _values(joined: str) -> tuple[str, ...]:
    return tuple(value.strip() for value in joined.split(",") if value.strip())


def _logged(output: str) -> list[LoggedCommit]:
    found = []
    for block in output.split(COMMIT_MARK)[1:]:
        commit, committed_at, trailers, assumption_trailers, repairs, releases, summary, rest = block.split(FIELD, 7)
        entries = [entry for entry in rest.split("\0") if entry.strip("\n")]
        pairs = tuple((entries[i].strip("\n"), entries[i + 1]) for i in range(0, len(entries) - 1, 2))
        found.append(
            LoggedCommit(
                commit.strip(),
                int(committed_at),
                summary,
                _values(trailers),
                pairs,
                _values(assumption_trailers),
                path_trailers(repairs),
                path_trailers(releases),
            )
        )
    return found


def commit_history(root: Path, head: str, since: str | None, trailer_key: str, assumption_key: str) -> list[LoggedCommit] | None:
    """Every commit `head` reaches and `since` does not (every one when None), newest first in history order (a commit
    before its parents, whatever their times), with the values of its Change trailer and its Assumption trailers, in one
    `git log`."""
    trailers = "".join(f"%(trailers:key={key},valueonly,separator=%x2C){FIELD}" for key in (trailer_key, assumption_key))
    trailers += "".join(f"{path_trailer_format(key)}{FIELD}" for key in (REPAIR_TRAILER, RELEASE_TRAILER))
    log_format = f"--format={COMMIT_MARK}%H{FIELD}%ct{FIELD}{trailers}%s{FIELD}"
    revisions = [head] if since is None else [head, f"^{since}"]
    output = _git(
        root, "log", "--topo-order", "--no-renames", "--diff-merges=dense-combined", "--name-status", "-z", log_format, *revisions, "--"
    )
    return None if output is None else _logged(output)


def renames_in_history(root: Path, head: str, since: str | None) -> list[tuple[str, str, int]] | None:
    """(old path, new path, when) for every rename `head` reaches and `since` does not, in one `git log -M`."""
    revisions = [head] if since is None else [head, f"^{since}"]
    output = _git(root, "log", "-M", "--diff-filter=R", "--name-status", "-z", f"--format={COMMIT_MARK}%ct{FIELD}", *revisions, "--")
    if output is None:
        return None
    found = []
    for block in output.split(COMMIT_MARK)[1:]:
        committed_at, _, rest = block.partition(FIELD)
        entries = [entry.strip("\n") for entry in rest.split("\0") if entry.strip("\n")]
        index = 0
        while index + 2 < len(entries):
            if entries[index].startswith("R"):
                found.append((entries[index + 1], entries[index + 2], int(committed_at)))
                index += 3
            else:
                index += 1
    return found


PATCH_MARK = "\x1d"


def markdown_patches(root: Path, head: str, since: str | None) -> dict[str, str] | None:
    """Each commit's zero-context patch to Markdown files, for every commit `head` reaches and `since` does not, in one
    `git log`: blobs in full, renames as a removal and an addition, a merge's as what it resolved (dense-combined)."""
    revisions = [head] if since is None else [head, f"^{since}"]
    output = _git(
        root,
        "log",
        "-p",
        "-U0",
        "--full-index",
        "--no-renames",
        "--no-color",
        "--no-ext-diff",
        "--diff-merges=dense-combined",
        f"--format={PATCH_MARK}%H",
        *revisions,
        "--",
        "*.md",
    )
    if output is None:
        return None
    patches = {}
    for block in output.split(PATCH_MARK)[1:]:
        commit, _, patch = block.partition("\n")
        patches[commit.strip()] = patch
    return patches


def commit_patches(root: Path, commits: list[str]) -> dict[str, str] | None:
    """Each commit's patch against its first parent, in one `git show`."""
    if not commits:
        return {}
    output = _git(root, "show", "--no-color", "--diff-merges=first-parent", "--patch", f"--format={PATCH_MARK}%H", *commits, "--")
    if output is None:
        return None
    patches = {}
    for block in output.split(PATCH_MARK)[1:]:
        commit, _, patch = block.partition("\n")
        patches[commit.strip()] = patch.strip("\n") + "\n"
    return patches


def line_touches(root: Path, tip: str, path: str) -> list[tuple[str, str | None]] | None:
    """(commit, its first parent) for each commit on `tip`'s first-parent line that changed a path against its first
    parent, newest first, in one `git log`; a root commit's parent is None."""
    output = _git(root, "log", "--first-parent", "--diff-merges=first-parent", "--no-renames", "--format=%H %P", tip, "--", path)
    if output is None:
        return None
    found = []
    for line in output.splitlines():
        commit, *parents = line.split()
        found.append((commit, parents[0] if parents else None))
    return found


def markdown_files_naming(root: Path, commit: str, needles: list[str]) -> list[str] | None:
    """The Markdown files in a commit's tree holding any of the fixed strings, in one `git grep`; None when git fails."""
    if not needles:
        return []
    patterns = [argument for needle in needles for argument in ("-e", needle)]
    completed = subprocess.run(
        ["git", "-C", str(root), "grep", "-l", "-F", "-z", *patterns, commit, "--", "*.md"], capture_output=True, text=True, check=False
    )
    if completed.returncode not in (0, 1):  # 1: nothing found
        return None
    return [entry.partition(":")[2] for entry in completed.stdout.split("\0") if entry]
