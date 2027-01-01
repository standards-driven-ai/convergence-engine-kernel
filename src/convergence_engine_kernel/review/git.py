"""Git effects for the review: the diff under review, file contents at a revision, and the main checkout."""

import json
import subprocess
from importlib import metadata
from pathlib import Path

from convergence_engine_kernel.errors import InvalidArgument

WORKING_TREE = "WORKTREE"  # a head meaning the files on disk, uncommitted changes included


def git(root: Path, *arguments: str) -> str:
    completed = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise InvalidArgument(f"git {' '.join(arguments)} failed: {completed.stderr.strip()}")
    return completed.stdout


def repository_root(start: Path) -> Path:
    return Path(git(start, "rev-parse", "--show-toplevel").strip())


def main_checkout(root: Path) -> Path:
    """The main checkout of the repository `root` belongs to, which is `root` itself unless it is a linked worktree."""
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip())
    return common.parent


def merge_base(root: Path, base: str, head: str) -> str:
    return git(root, "merge-base", base, "HEAD" if head == WORKING_TREE else head).strip()


def is_ancestor(root: Path, ancestor: str, descendant: str) -> bool:
    """Whether `descendant` (HEAD for the working tree) contains `ancestor`; a commit is its own ancestor."""
    later = "HEAD" if descendant == WORKING_TREE else descendant
    completed = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", ancestor, later], capture_output=True, check=False)
    return completed.returncode == 0


def holds(root: Path, branch: str, head: str) -> bool:
    """Whether `branch` already contains `head` (HEAD for the working tree), so a diff from their merge base hides its commits."""
    return is_ancestor(root, "HEAD" if head == WORKING_TREE else head, branch)


def commit_of(root: Path, revision: str) -> str | None:
    """The full commit hash `revision` names, or None when it names no commit here."""
    completed = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}"], capture_output=True, text=True, check=False
    )
    return completed.stdout.strip() if completed.returncode == 0 else None


LOCAL_DEFAULT_BRANCHES = ("main", "master")  # tried, in order, when `init.defaultBranch` names no branch here


def default_branch(root: Path) -> str | None:
    """The repository's default branch: the remote's (`origin/HEAD`), else the local one (`init.defaultBranch`, else `main` or
    `master`) when it exists; None when none does."""
    remote = subprocess.run(
        ["git", "-C", str(root), "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD"], capture_output=True, text=True, check=False
    )
    if remote.returncode == 0 and remote.stdout.strip():
        return remote.stdout.strip()
    configured = subprocess.run(
        ["git", "-C", str(root), "config", "--get", "init.defaultBranch"], capture_output=True, text=True, check=False
    )
    candidates = ([configured.stdout.strip()] if configured.stdout.strip() else []) + list(LOCAL_DEFAULT_BRANCHES)
    return next((name for name in candidates if object_exists(root, f"refs/heads/{name}")), None)


def object_exists(root: Path, specification: str) -> bool:
    """Whether `git cat-file -e` finds the object: a commit (`<sha>^{commit}`) or a file at a revision (`<sha>:<path>`)."""
    return subprocess.run(["git", "-C", str(root), "cat-file", "-e", specification], capture_output=True, check=False).returncode == 0


def diff_text(root: Path, start: str, head: str) -> str:
    revisions = [start] if head == WORKING_TREE else [start, head]
    return git(root, "diff", "-U0", "--no-color", "--find-renames", *revisions)


def file_at(root: Path, revision: str, path: str) -> str | None:
    """A file's text at a revision; None when it does not exist there or is not UTF-8 text."""
    if revision == WORKING_TREE:
        target = root / path
        data = target.read_bytes() if target.is_file() else None
    else:
        shown = subprocess.run(["git", "-C", str(root), "show", f"{revision}:{path}"], capture_output=True, check=False)
        data = shown.stdout if shown.returncode == 0 else None
    try:
        return data.decode("utf-8") if data is not None else None
    except UnicodeDecodeError:
        return None


def full_diff_text(root: Path, start: str, head: str, excluded: tuple[str, ...]) -> str:
    """The reviewed diff with context, as a reader sees it: the paths in `excluded` left out."""
    revisions = [start] if head == WORKING_TREE else [start, head]
    return git(root, "diff", "--no-color", "--find-renames", *revisions, "--", ".", *(f":(exclude){path}" for path in excluded))


def line_counts(root: Path, start: str, head: str, paths: list[str]) -> dict[str, tuple[int, int]]:
    """Lines added and removed in each of `paths` from `start` to `head` (the files on disk for the working tree); a binary
    file counts no lines."""
    if not paths:
        return {}
    revisions = [start] if head == WORKING_TREE else [start, head]
    counts: dict[str, tuple[int, int]] = {}
    for line in git(root, "diff", "--numstat", "--no-renames", *revisions, "--", *paths).splitlines():
        added, removed, path = line.split("\t", 2)
        counts[path] = (int(added) if added.isdigit() else 0, int(removed) if removed.isdigit() else 0)
    return counts


KERNEL_DISTRIBUTION = "convergence-engine-kernel"


def running_kernel_commit() -> str | None:
    """The commit of the kernel these tools run from: the commit an installed kernel was built from (its pin), or the
    checkout's HEAD for an editable install, as in the kernel's own repository; None when neither records one."""
    try:
        direct_url = metadata.distribution(KERNEL_DISTRIBUTION).read_text("direct_url.json")
    except metadata.PackageNotFoundError:
        direct_url = None
    origin = json.loads(direct_url) if direct_url else {}
    commit = origin.get("vcs_info", {}).get("commit_id") if isinstance(origin, dict) else None
    if isinstance(commit, str):
        return commit
    source = Path(__file__).resolve().parents[3]
    completed = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    return completed.stdout.strip() if completed.returncode == 0 and (source / "record-kinds.yaml").is_file() else None
