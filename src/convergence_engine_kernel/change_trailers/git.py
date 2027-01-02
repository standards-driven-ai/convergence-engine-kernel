"""Git effects for Change trailers: each function runs git and decides nothing.

A function raises `HistoryUnavailable` when git cannot answer, so a caller never reads "nothing" for "unknown".
"""

import os
import subprocess
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.versions.history import (
    ASSUMPTION_TRAILER,
    CHANGE_TRAILER,
    RELEASE_TRAILER,
    REPAIR_TRAILER,
    HistoryUnavailable,
    path_trailer_format,
    path_trailers,
)

FIELD_SEPARATOR = "\x1f"
COMMIT_SEPARATOR = "\x1e"


EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"  # git's empty tree, the parent side of a root commit


@dataclass(frozen=True)
class CommitFacts:
    """One commit: its parents, tree, trailers, and the paths it changed against its first parent."""

    commit: str
    parents: tuple[str, ...]
    tree: str
    change_uuids: tuple[str, ...]
    paths: tuple[str, ...]
    assumption_uuids: tuple[str, ...] = ()  # its `Relies-On-Assumption-UUID` trailers
    repairs: tuple[tuple[str, str], ...] = ()  # (Assumption, path) for each `Repairs-Assumption-Path` trailer
    releases: tuple[tuple[str, str], ...] = ()  # (Assumption, path) for each `Releases-Assumption-Path` trailer

    @property
    def is_merge(self) -> bool:
        return len(self.parents) > 1


@dataclass(frozen=True)
class CommitIdentity:
    """What `git commit-tree` needs to make a commit again with the same author, committer, times and message."""

    author_name: str
    author_email: str
    author_date: str
    committer_name: str
    committer_email: str
    committer_date: str
    message: str


def run(root: Path, *arguments: str, stdin: str | None = None, environment: Mapping[str, str] | None = None) -> str:
    completed = subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        text=True,
        check=False,
        input=stdin,
        env={**os.environ, **environment} if environment else None,
    )
    if completed.returncode != 0:
        raise HistoryUnavailable(f"git {arguments[0]} failed: {completed.stderr.strip() or 'no output'}")
    return completed.stdout


def run_status(root: Path, *arguments: str) -> tuple[int, str]:
    """The exit code and output of a git command whose non-zero exit is an answer, not a failure."""
    completed = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=False)
    return completed.returncode, completed.stdout


def resolve(root: Path, revision: str) -> str | None:
    code, output = run_status(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{revision}^{{commit}}")
    return output.strip() if code == 0 else None


def git_directory(root: Path) -> Path:
    """This worktree's own git directory, which no other worktree shares."""
    return Path(run(root, "rev-parse", "--path-format=absolute", "--git-dir").strip())


def trailer_values(message: str, key: str = CHANGE_TRAILER) -> tuple[str, ...]:
    """The values of one trailer (`Change-UUID` by default) a commit message carries, as git reads trailers."""
    output = run(Path("."), "interpret-trailers", "--parse", "--no-divider", stdin=message)
    values = []
    for line in output.splitlines():
        found, _, value = line.partition(":")
        if found.strip().lower() == key.lower() and value.strip():
            values.append(value.strip())
    return tuple(values)


def with_trailers(message: str, uuids: Iterable[str], key: str = CHANGE_TRAILER) -> str:
    """The message with a trailer (`Change-UUID` by default) for each UUID it does not yet name, added by
    `git interpret-trailers`."""
    arguments = ["interpret-trailers", "--no-divider", "--if-exists", "addIfDifferent"]
    for uuid in uuids:
        arguments += ["--trailer", f"{key}: {uuid}"]
    return run(Path("."), *arguments, stdin=message)


def staged_paths(root: Path) -> frozenset[str]:
    """Every path the index changes against HEAD (every path it holds before the first commit)."""
    if resolve(root, "HEAD") is None:
        return frozenset(run(root, "ls-files", "-z").split("\0")) - {""}
    return frozenset(run(root, "diff", "--cached", "--no-renames", "--name-only", "-z", "HEAD").split("\0")) - {""}


def staged_tree(root: Path) -> str:
    return run(root, "write-tree").strip()


def tree_paths(root: Path, revision: str, under: str) -> dict[str, str]:
    """Each file under a directory in a revision's tree (`:` for the index), mapped to its blob."""
    if revision == ":":
        output = run(root, "ls-files", "-s", "-z", "--", under)
        entries = (entry.split("\t", 1) for entry in output.split("\0") if entry)
        return {path: meta.split()[1] for meta, path in entries}
    output = run(root, "ls-tree", "-r", "-z", revision, "--", under)
    entries = (entry.split("\t", 1) for entry in output.split("\0") if entry)
    return {path: meta.split()[2] for meta, path in entries}


def read_objects(root: Path, names: Iterable[str]) -> dict[str, str]:
    """Each named object's text (a blob ID, or `rev:path`), read through one `git cat-file --batch`; a missing one is left out."""
    wanted = list(dict.fromkeys(names))
    if not wanted:
        return {}
    completed = subprocess.run(
        ["git", "-C", str(root), "cat-file", "--batch"], input=("\n".join(wanted) + "\n").encode(), capture_output=True, check=False
    )
    if completed.returncode != 0:
        raise HistoryUnavailable("git could not read file contents")
    texts: dict[str, str] = {}
    output = completed.stdout
    position = 0
    for name in wanted:
        end = output.index(b"\n", position)
        header = output[position:end].decode().split()
        position = end + 1
        if len(header) < 3 or header[1] != "blob":
            continue
        size = int(header[2])
        texts[name] = output[position : position + size].decode("utf-8", errors="replace")
        position += size + 1
    return texts


_LOG_FORMAT = (
    "--format="
    + COMMIT_SEPARATOR
    + FIELD_SEPARATOR.join(
        (
            "%H",
            "%P",
            "%T",
            f"%(trailers:key={CHANGE_TRAILER},valueonly,separator=%x2C)",
            f"%(trailers:key={ASSUMPTION_TRAILER},valueonly,separator=%x2C)",
            path_trailer_format(REPAIR_TRAILER),
            path_trailer_format(RELEASE_TRAILER),
            "",
        )
    )
)


def _values(joined: str) -> tuple[str, ...]:
    return tuple(value.strip() for value in joined.split(",") if value.strip())


def commits_in_range(root: Path, base: str, head: str) -> list[CommitFacts]:
    """Every commit `head` reaches and `base` does not, oldest first, each with the paths it changed against its first parent."""
    return commits_of(root, head, f"^{base}")


def commits_of(root: Path, *revisions: str) -> list[CommitFacts]:
    """The commits the revision arguments select (`HEAD --not --remotes`, `head ^base`), parents before children."""
    output = run(
        root, "log", "--reverse", "--topo-order", "--no-renames", "--diff-merges=first-parent", "--name-only", "-z", _LOG_FORMAT,
        *revisions, "--",
    )  # fmt: skip
    found = []
    for block in output.split(COMMIT_SEPARATOR)[1:]:
        commit, parents, tree, trailers, assumption_trailers, repairs, releases, names = block.split(FIELD_SEPARATOR, 7)
        found.append(
            CommitFacts(
                commit=commit,
                parents=tuple(parents.split()),
                tree=tree,
                change_uuids=_values(trailers),
                paths=tuple(path.strip("\n") for path in names.split("\0") if path.strip("\n")),
                assumption_uuids=_values(assumption_trailers),
                repairs=path_trailers(repairs),
                releases=path_trailers(releases),
            )
        )
    return found


def first_parent_commits(root: Path, base: str, head: str) -> list[str]:
    """The commits on `head`'s first-parent line after `base`, oldest first: what landed on a branch."""
    return run(root, "rev-list", "--first-parent", "--reverse", head, f"^{base}", "--").split()


def unpushed_commits(root: Path, head: str) -> frozenset[str]:
    """The commits `head` reaches that no remote-tracking branch does: the only ones a repair may rewrite."""
    return frozenset(run(root, "rev-list", head, "--not", "--remotes", "--").split())


# Marks the lines of `git log` output that name a commit, apart from the paths `--name-only` lists after each.
COMMIT_LINE_PREFIX = "commit "


def sealing_commit(root: Path, path: str, branch: str) -> str | None:
    """The commit on `branch`'s first-parent line that first held the file at `path`: a merge, whose change is read against
    its first parent, or a commit made there directly. None while the file has not reached it, or when git cannot tell."""
    status, output = run_status(
        root,
        "log",
        "--first-parent",
        "--diff-merges=first-parent",
        "--diff-filter=A",
        "--name-only",
        f"--format={COMMIT_LINE_PREFIX}%H",
        branch,
        "--",
        path,
    )
    commits = [line.removeprefix(COMMIT_LINE_PREFIX) for line in output.splitlines() if line.startswith(COMMIT_LINE_PREFIX)]
    return commits[-1] if status == 0 and commits else None


def is_ancestor(root: Path, ancestor: str, descendant: str) -> bool:
    """Whether `ancestor` is `descendant` or in its history."""
    status, _ = run_status(root, "merge-base", "--is-ancestor", ancestor, descendant)
    return status == 0


def merge_base(root: Path, first: str, second: str) -> str | None:
    code, output = run_status(root, "merge-base", first, second)
    return output.strip() if code == 0 else None


def tree_differences(root: Path, first: str, second: str, added_only: bool = False) -> frozenset[str]:
    """The paths that differ between two trees; with `added_only`, only those `second` adds."""
    selection = ["--diff-filter=A"] if added_only else []
    return frozenset(run(root, "diff", "--no-renames", "--name-only", "-z", *selection, first, second).split("\0")) - {""}


def commit_identity(root: Path, commit: str) -> CommitIdentity:
    output = run(
        root,
        "show",
        "-s",
        "--format=" + FIELD_SEPARATOR.join(("%an", "%ae", "%ad", "%cn", "%ce", "%cd", "%B")),
        "--date=raw",
        commit,
    )
    author_name, author_email, author_date, committer_name, committer_email, committer_date, message = output.split(FIELD_SEPARATOR, 6)
    return CommitIdentity(
        author_name, author_email, author_date, committer_name, committer_email, committer_date, message.removesuffix("\n")
    )


_SIGNATURE_HEADERS = ("gpgsig ", "gpgsig-sha256 ")


def carries_signature(raw_commit: str) -> bool:
    """Whether a commit object's text carries a signature header: git writes an OpenPGP, SSH or X.509 signature as
    `gpgsig` (or `gpgsig-sha256`) among the headers before the message."""
    headers = raw_commit.split("\n\n", 1)[0]
    return any(line.startswith(_SIGNATURE_HEADERS) for line in headers.split("\n"))


def is_signed(root: Path, commit: str) -> bool:
    return carries_signature(run(root, "cat-file", "commit", commit))


def commit_tree(root: Path, tree: str, parents: Iterable[str], identity: CommitIdentity, sign: bool = False) -> str:
    """A new commit of `tree` with the given parents, author, committer, times and message."""
    arguments = ["commit-tree", *(["-S"] if sign else []), tree]
    for parent in parents:
        arguments += ["-p", parent]
    environment = {
        "GIT_AUTHOR_NAME": identity.author_name,
        "GIT_AUTHOR_EMAIL": identity.author_email,
        "GIT_AUTHOR_DATE": identity.author_date,
        "GIT_COMMITTER_NAME": identity.committer_name,
        "GIT_COMMITTER_EMAIL": identity.committer_email,
        "GIT_COMMITTER_DATE": identity.committer_date,
    }
    return run(root, *arguments, stdin=identity.message, environment=environment).strip()


def current_branch(root: Path) -> str | None:
    code, output = run_status(root, "symbolic-ref", "-q", "HEAD")
    return output.strip() if code == 0 else None


def update_ref(root: Path, ref: str, new: str, old: str, reason: str) -> None:
    run(root, "update-ref", "-m", reason, ref, new, old)


def git_path(root: Path, name: str) -> Path:
    """A file in this worktree's git directory, such as MERGE_HEAD, whether it exists or not."""
    return Path(run(root, "rev-parse", "--path-format=absolute", "--git-path", name).strip())
