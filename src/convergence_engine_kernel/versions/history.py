"""What git holds about a repository's history: each function runs one git command and decides nothing.

A function returns None, or raises `HistoryUnavailable`, when git cannot answer; it never answers "nothing" for
"unknown". Paths are bytes-sorted and taken with rename detection off, so a rename is a deletion and an addition.
"""

import os
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.errors import KernelError

FIELD = "\x1f"  # between the fields of one commit in a --format line
COMMIT_MARK = "\x1e"  # starts each commit's header in log output
CHANGE_TRAILER = "Change-UUID"
ASSUMPTION_TRAILER = "Relies-On-Assumption-UUID"  # an Assumption a commit's changes rest on, one trailer for each
# A later commit corrects the files committed under an Assumption: `{assumption_uuid} {path}`, one trailer for each file.
REPAIR_TRAILER = "Repairs-Assumption-Path"  # a file that rests on the Assumption and no commit named
RELEASE_TRAILER = "Releases-Assumption-Path"  # a file committed under the Assumption that does not rest on it
PATH_TRAILER_SEPARATOR = "\x1d"  # between the values of one path trailer in a --format line; a path holds no control character


def path_trailer_format(key: str) -> str:
    """The `git log --format` placeholder for every value of a path trailer, joined by PATH_TRAILER_SEPARATOR."""
    return f"%(trailers:key={key},valueonly,separator=%x1D)"


def path_trailer(value: str) -> tuple[str, str] | None:
    """`{assumption_uuid} {path}` as the pair it names; None for any other form. Pure."""
    assumption_uuid, _, path = value.strip().partition(" ")
    path = path.strip()
    return (assumption_uuid, path) if assumption_uuid and path else None


def path_trailers(joined: str) -> tuple[tuple[str, str], ...]:
    """Every well-formed value of a path trailer, as `path_trailer_format` joins them. Pure."""
    return tuple(pair for value in joined.split(PATH_TRAILER_SEPARATOR) if (pair := path_trailer(value)) is not None)


NULL_BLOB = "0" * 40


class HistoryUnavailable(KernelError):
    """Git cannot give the history a question needs; the message names why and what to run."""


@dataclass(frozen=True)
class LineCommit:
    """One commit on a branch's first-parent line."""

    commit: str
    committed_at: int  # seconds since the epoch, the committer's time


@dataclass(frozen=True)
class PathChange:
    """One path a commit changed against its first parent, with the blob on each side (NULL_BLOB where absent)."""

    path: str
    status: str
    old_blob: str
    new_blob: str


@dataclass(frozen=True)
class CommitChanges:
    commit: str
    change_uuids: tuple[str, ...]  # the commit's Change-UUID trailers
    paths: tuple[PathChange, ...]


def _git(root: Path, *arguments: str, stdin: str | None = None, environment: dict[str, str] | None = None) -> str | None:
    completed = subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        text=True,
        check=False,
        input=stdin,
        env={**os.environ, **environment} if environment else None,
    )
    return completed.stdout if completed.returncode == 0 else None


def tracked_paths(root: Path, pathspec: str) -> list[str]:
    """The paths git tracks in the working tree that match a pathspec."""
    output = _git(root, "ls-files", "-z", "--", pathspec)
    return [path for path in (output or "").split("\0") if path]


def tree_blobs(root: Path, commit: str, under: str) -> dict[str, str]:
    """Each file under a directory in a commit's tree, mapped to its blob."""
    output = _git(root, "ls-tree", "-r", "-z", commit, "--", under)
    if output is None:
        raise HistoryUnavailable(f"git could not list {under} in commit {commit}")
    entries = (entry.split("\t", 1) for entry in output.split("\0") if entry)
    return {path: meta.split()[2] for meta, path in entries}


def common_git_directory(root: Path) -> Path:
    """The git directory every worktree of a clone shares."""
    output = _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if output is None:
        raise HistoryUnavailable(f"{root} is not in a git repository")
    return Path(output.strip())


def is_shallow(root: Path) -> bool:
    return (_git(root, "rev-parse", "--is-shallow-repository") or "").strip() == "true"


def shallow_commits_in_range(root: Path, tip: str, since: str) -> frozenset[str]:
    """The clone's shallow boundary commits that `tip` reaches and `since` does not: where the range is cut short."""
    shallow_file = common_git_directory(root) / "shallow"
    if not shallow_file.is_file():
        return frozenset()
    boundary = frozenset(shallow_file.read_text(encoding="ascii").split())
    output = _git(root, "rev-list", tip, f"^{since}", "--")
    if output is None:
        raise HistoryUnavailable(f"git could not list the commits of {since}..{tip}")
    return boundary & frozenset(output.split())


def promisor_remote(root: Path) -> str | None:
    """The remote a clone made without file contents fetches missing objects from; None for a full clone."""
    named = (_git(root, "config", "--get", "extensions.partialClone") or "").strip()
    if named:
        return named
    for line in (_git(root, "config", "--get-regexp", r"^remote\..*\.promisor$") or "").splitlines():
        key, _, value = line.partition(" ")
        if value.strip() == "true":
            return key.removeprefix("remote.").removesuffix(".promisor")
    return None


def remote_default_branch(root: Path) -> str | None:
    """The branch the origin remote names as its default, as fetched (`refs/remotes/origin/HEAD`)."""
    output = _git(root, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    return output.strip() or None if output else None


def resolve_commit(root: Path, revision: str) -> str | None:
    output = _git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{revision}^{{commit}}")
    return output.strip() if output else None


def is_ancestor(root: Path, earlier: str, later: str) -> bool:
    completed = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", earlier, later], capture_output=True, check=False)
    return completed.returncode == 0


def first_parent_line(root: Path, tip: str, since: str | None) -> list[LineCommit]:
    """The commits on `tip`'s first-parent line after `since` (all of them when None), oldest first."""
    revisions = [tip] if since is None else [tip, f"^{since}"]
    output = _git(root, "log", "--first-parent", "--reverse", f"--format=%H{FIELD}%ct", *revisions, "--")
    if output is None:
        raise HistoryUnavailable(f"git could not list the first-parent line of {tip}")
    commits = []
    for line in output.splitlines():
        commit, _, committed_at = line.partition(FIELD)
        commits.append(LineCommit(commit=commit, committed_at=int(committed_at)))
    return commits


def commit_parents(root: Path, tip: str, since: str | None) -> dict[str, tuple[str, ...]]:
    """Every commit `tip` reaches and `since` does not, to its parents, first parent first."""
    revisions = [tip] if since is None else [tip, f"^{since}"]
    output = _git(root, "rev-list", "--parents", *revisions, "--")
    if output is None:
        raise HistoryUnavailable(f"git could not list the parents of the commits of {tip}")
    return {commit: tuple(parents) for commit, *parents in (line.split() for line in output.splitlines() if line)}


@dataclass(frozen=True)
class TrailedMerge:
    """A merge commit that names Changes by trailer: one that resolved conflicts (a clean merge names none)."""

    commit: str
    parents: tuple[str, ...]
    tree: str
    change_uuids: tuple[str, ...]


def trailed_merges(root: Path, tip: str, since: str | None) -> list[TrailedMerge]:
    """Every merge commit `tip` reaches and `since` does not that carries a `Change-UUID` trailer, oldest first."""
    revisions = [tip] if since is None else [tip, f"^{since}"]
    trailers = f"%(trailers:key={CHANGE_TRAILER},valueonly,separator=%x2C)"
    output = _git(root, "log", "--merges", "--reverse", f"--format={COMMIT_MARK}%H{FIELD}%P{FIELD}%T{FIELD}{trailers}", *revisions, "--")
    if output is None:
        raise HistoryUnavailable(f"git could not list the merge commits of {tip}")
    found = []
    for block in output.split(COMMIT_MARK)[1:]:
        commit, parents, tree, values = block.split(FIELD, 3)
        change_uuids = tuple(value.strip() for value in values.split(",") if value.strip())
        if change_uuids:
            found.append(TrailedMerge(commit.strip(), tuple(parents.split()), tree.strip(), change_uuids))
    return found


def merge_tree(root: Path, first: str, second: str) -> tuple[bool, str, frozenset[str]]:
    """What git's own merge of two commits gives: whether it is clean, its tree, and the paths that conflict."""
    arguments = ["git", "-C", str(root), "merge-tree", "--write-tree", "--name-only", "-z", first, second]
    completed = subprocess.run(arguments, capture_output=True, text=True, check=False)
    if completed.returncode not in (0, 1):
        raise HistoryUnavailable(f"git could not merge {first} and {second} to compare")
    tree, _, rest = completed.stdout.partition("\0")
    conflicted, _, _ = rest.partition("\0\0")
    return completed.returncode == 0, tree, frozenset(path for path in conflicted.split("\0") if path)


def merge_base(root: Path, first: str, second: str) -> str | None:
    output = _git(root, "merge-base", first, second)
    return output.strip() or None if output else None


def tree_differences(root: Path, first: str, second: str) -> frozenset[str]:
    """The paths that differ between two trees or commits."""
    output = _git(root, "diff", "--no-renames", "--name-only", "-z", first, second, "--")
    if output is None:
        raise HistoryUnavailable(f"git could not compare {first} with {second}")
    return frozenset(output.split("\0")) - {""}


def count_line_commits_outside(root: Path, tip: str, head: str) -> int:
    """How many commits on `tip`'s first-parent line are not ancestors of `head`."""
    output = _git(root, "rev-list", "--first-parent", "--count", tip, f"^{head}", "--")
    if output is None:
        raise HistoryUnavailable(f"git could not compare {head} with the first-parent line of {tip}")
    return int(output.strip())


def _parse_raw_entries(entries: list[str]) -> list[PathChange]:
    """`--raw -z` entries: `:mode mode blob blob status` then the path, one NUL-separated field each."""
    changes = []
    position = 0
    while position + 1 < len(entries):
        meta = entries[position].lstrip("\n")
        if not meta.startswith(":"):
            position += 1
            continue
        fields = meta[1:].split()
        changes.append(PathChange(path=entries[position + 1], status=fields[4][0], old_blob=fields[2], new_blob=fields[3]))
        position += 2
    return changes


def _parse_log(output: str) -> list[CommitChanges]:
    """Log output in which each commit starts COMMIT_MARK, hash, FIELD, trailers, FIELD, then its `--raw -z` entries."""
    found = []
    for block in output.split(COMMIT_MARK)[1:]:
        commit, _, rest = block.partition(FIELD)
        trailers, _, raw = rest.partition(FIELD)
        change_uuids = tuple(value.strip() for value in trailers.split(",") if value.strip())
        found.append(CommitChanges(commit=commit.strip(), change_uuids=change_uuids, paths=tuple(_parse_raw_entries(raw.split("\0")))))
    return found


_LOG_FORMAT = f"--format={COMMIT_MARK}%H{FIELD}%(trailers:key={CHANGE_TRAILER},valueonly,separator=%x2C){FIELD}"


def first_parent_changes(root: Path, tip: str, since: str | None, pathspec: Iterable[str] = ()) -> list[CommitChanges]:
    """Each first-parent commit after `since`, oldest first, with what it changed against its first parent.

    A merge commit's change is the whole of what it brought in, so a request merged any way is one entry per commit.
    """
    revisions = [tip] if since is None else [tip, f"^{since}"]
    output = _git(
        root, "log", "--first-parent", "--diff-merges=first-parent", "--reverse", "--no-renames", "--raw", "--no-abbrev", "-z", _LOG_FORMAT,
        *revisions, "--", *pathspec,
    )  # fmt: skip
    if output is None:
        raise HistoryUnavailable(f"git could not read the changes on the first-parent line of {tip}")
    return _parse_log(output)


def own_commit_changes(root: Path, tip: str, since: str | None) -> list[CommitChanges]:
    """Every commit that is not a merge, reachable from `tip` and not from `since`, with what it changed itself."""
    revisions = [tip] if since is None else [tip, f"^{since}"]
    output = _git(root, "log", "--no-merges", "--reverse", "--no-renames", "--raw", "--no-abbrev", "-z", _LOG_FORMAT, *revisions, "--")
    if output is None:
        raise HistoryUnavailable(f"git could not read the commits of {' '.join(revisions)}")
    return _parse_log(output)


def missing_objects(root: Path, tip: str, since: str | None) -> frozenset[str]:
    """Objects the commits after `since` reach but the clone does not hold, found without fetching any."""
    revisions = [tip] if since is None else [tip, f"^{since}"]
    output = _git(root, "rev-list", "--objects", "--missing=print", "--no-object-names", *revisions, "--")
    if output is None:
        raise HistoryUnavailable(f"git could not list the objects of {tip}")
    return frozenset(line[1:] for line in output.splitlines() if line.startswith("?"))


def fetch_objects(root: Path, remote: str, object_ids: Iterable[str]) -> None:
    """Fetch every named object in one request, as git itself does for a clone without file contents."""
    wanted = "\n".join(sorted(object_ids)) + "\n"
    output = _git(
        root, "-c", "fetch.negotiationAlgorithm=noop", "fetch", remote, "--no-tags", "--no-write-fetch-head",
        "--recurse-submodules=no", "--filter=blob:none", "--stdin", stdin=wanted,
    )  # fmt: skip
    if output is None:
        raise HistoryUnavailable(f"git could not fetch the needed file contents from {remote} in one request")


def read_blobs(root: Path, blobs: Iterable[str]) -> dict[str, str]:
    """Each blob's text, named by its ID or as `commit:path`, read through one `git cat-file --batch`; a blob that
    cannot be read is left out."""
    wanted = sorted(set(blobs) - {NULL_BLOB})
    if not wanted:
        return {}
    completed = subprocess.run(
        ["git", "-C", str(root), "cat-file", "--batch"], input=("\n".join(wanted) + "\n").encode(), capture_output=True, check=False
    )
    if completed.returncode != 0:
        raise HistoryUnavailable("git could not read file contents from history")
    texts: dict[str, str] = {}
    output = completed.stdout
    position = 0
    for blob in wanted:
        header_end = output.index(b"\n", position)
        header = output[position:header_end].decode().split()
        position = header_end + 1
        if len(header) < 3 or header[1] != "blob":
            continue
        size = int(header[2])
        texts[blob] = output[position : position + size].decode("utf-8", errors="replace")
        position += size + 1
    return texts


def commit_graph_files_exist(root: Path) -> bool:
    objects = common_git_directory(root) / "objects" / "info"
    return (objects / "commit-graph").is_file() or (objects / "commit-graphs" / "commit-graph-chain").is_file()


def set_config(root: Path, key: str, value: str) -> None:
    if _git(root, "config", key, value) is None:
        raise HistoryUnavailable(f"git could not set {key}")


def write_commit_graph(root: Path) -> None:
    """Add the commits not yet in the commit-graph, with changed-path filters, as a new layer."""
    if _git(root, "commit-graph", "write", "--reachable", "--changed-paths", "--split") is None:
        raise HistoryUnavailable("git could not write the commit-graph")
