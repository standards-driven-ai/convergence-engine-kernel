"""Which files a change touches, and which files history deleted, read from git.

History is read in bulk: one `git log` per lint run lists every deletion, and, only when a reference needs it, one
`git cat-file --batch` reads every deleted record's last text. Neither grows with the number of references.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

_COMMIT_MARK = "\x00"  # git prints it (`%x00`) before each commit in the deletion log; no path holds it
UNCOMMITTED = "HEAD"  # the revision that still holds a file deleted in the working tree but not yet committed


@dataclass(frozen=True)
class DeletedFile:
    path: str  # relative to the root lint was given
    revision: str  # a revision that still holds the file: its deleting commit's parent, or HEAD while uncommitted


def _git_lines(root: Path, *arguments: str) -> list[str] | None:
    completed = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        return None
    return [line for line in completed.stdout.splitlines() if line]


def tracked_paths(root: Path) -> list[str] | None:
    """Every file git tracks under `root`, relative to it; None when `root` is not in a git repository."""
    return _git_lines(root, "ls-files", "--cached")


def untracked_paths(root: Path) -> list[str] | None:
    """Every file git would add under `root`: untracked and not ignored; None outside a git repository."""
    return _git_lines(root, "ls-files", "--others", "--exclude-standard")


def changed_paths(root: Path, since: str) -> frozenset[str] | None:
    """Paths, relative to `root`, that differ from `since` in the working tree or are untracked.

    None when `root` is not in a git repository or `since` does not resolve, so the caller checks every file.
    """
    if _git_lines(root, "rev-parse", "--verify", "--quiet", f"{since}^{{commit}}") is None:
        return None
    differing = _git_lines(root, "diff", "--name-only", "--relative", since)
    untracked = _git_lines(root, "ls-files", "--others", "--exclude-standard")
    if differing is None or untracked is None:
        return None
    return frozenset(differing) | frozenset(untracked)


def deletions_from_log(lines: Sequence[str]) -> list[DeletedFile]:
    """The deletions a `git log --diff-filter=D --name-only --format=%x00%H` prints, newest first. Pure."""
    deleted: list[DeletedFile] = []
    commit = None
    for line in lines:
        if line.startswith(_COMMIT_MARK):
            commit = line.removeprefix(_COMMIT_MARK)
        elif commit is not None:
            deleted.append(DeletedFile(line, f"{commit}^"))
    return deleted


def deleted_files(root: Path) -> list[DeletedFile]:
    """Every file under `root` deleted in its history or in the working tree, newest first; empty outside git.

    Rename detection is off: a record deleted in the commit that adds a similar one is still a deletion, not a rename.
    A shallow clone lists only the deletions its history holds."""
    in_tree = _git_lines(root, "diff", "--no-renames", "--name-only", "--diff-filter=D", "--relative", UNCOMMITTED) or []
    # A merge's own changes count against its first parent, so a deletion made while resolving a merge is seen.
    in_history = _git_lines(
        root,
        "log",
        "--no-renames",
        "--diff-merges=first-parent",
        "--diff-filter=D",
        "--name-only",
        "--format=%x00%H",
        "--relative",
        "--",
        ".",
    )
    return [DeletedFile(path, UNCOMMITTED) for path in in_tree] + deletions_from_log(in_history or [])


def deleted_paths(root: Path) -> frozenset[str]:
    """Paths, relative to `root`, of files deleted in its history or in the working tree; empty outside git."""
    return frozenset(deleted.path for deleted in deleted_files(root))


def batch_contents(output: bytes, count: int) -> list[bytes | None]:
    """Each object's content from `git cat-file --batch` output, in request order; None for a missing one. Pure."""
    contents: list[bytes | None] = []
    position = 0
    for _ in range(count):
        end = output.index(b"\n", position)
        header = output[position:end].split(b" ")
        position = end + 1
        if header[-1] == b"missing" or len(header) != 3:
            contents.append(None)
            continue
        size = int(header[2])
        contents.append(output[position : position + size])
        position += size + 1  # the content is followed by a newline
    return contents


def deleted_texts(root: Path, deleted: Sequence[DeletedFile]) -> dict[DeletedFile, str]:
    """The last text of each deleted file, read in one `git cat-file --batch`; a file git cannot give is left out."""
    if not deleted:
        return {}
    # `rev:./path` names the path relative to the directory git runs in, which is `root`.
    request = "".join(f"{file.revision}:./{file.path}\n" for file in deleted).encode("utf-8")
    completed = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"], input=request, capture_output=True, check=False)
    if completed.returncode != 0:
        return {}
    texts = {}
    for file, content in zip(deleted, batch_contents(completed.stdout, len(deleted)), strict=True):
        if content is not None:
            texts[file] = content.decode("utf-8", errors="replace")
    return texts


def union_merged_paths(root: Path, paths: list[str]) -> frozenset[str]:
    """The paths git merges with its union driver (`merge=union` in `.gitattributes`); empty outside git."""
    if not paths:
        return frozenset()
    completed = subprocess.run(
        ["git", "-C", str(root), "check-attr", "-z", "--stdin", "merge"],
        input="\0".join(paths) + "\0",
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        return frozenset()
    fields = completed.stdout.split("\0")
    return frozenset(fields[i] for i in range(0, len(fields) - 2, 3) if fields[i + 2] == "union")
