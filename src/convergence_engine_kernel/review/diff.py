"""Parsing `git diff -U0` output into one change per file."""

import re
from dataclasses import dataclass
from typing import Literal

_HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")
# A version line in YAML (`version: 1.2.0`) or TOML (`version = "1.2.0"`), at any indentation.
VERSION_LINE = re.compile(r"""^\s*version\s*[:=]\s*["']?[^\s"']+["']?\s*$""")

ChangeStatus = Literal["added", "modified", "deleted", "renamed"]


@dataclass(frozen=True)
class FileChange:
    path: str  # the new path; the old path for a deletion
    old_path: str | None  # set only for a rename
    status: ChangeStatus
    added: tuple[tuple[int, str], ...]  # (line number in the new file, text)
    removed: tuple[tuple[int, str], ...]  # (line number in the old file, text)

    @property
    def is_version_bump_only(self) -> bool:
        """A modified file whose every added and removed line is a version line: nothing for a reviewer to read."""
        lines = [text for _, text in self.added + self.removed]
        return self.status == "modified" and bool(lines) and all(VERSION_LINE.match(text) for text in lines)


def without_line_markers(diff: str) -> str:
    """The diff with each line's leading `+`, `-` or space removed, so text a change wraps across lines reads as written."""
    return "\n".join(line[1:] if line[:1] in ("+", "-", " ") else line for line in diff.splitlines())


def _file_blocks(diff: str) -> list[list[str]]:
    blocks: list[list[str]] = []
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            blocks.append([])
        if blocks:
            blocks[-1].append(line)
    return blocks


def _strip_prefix(path: str) -> str:
    return path[2:] if path[:2] in ("a/", "b/") else path


def _file_change(block: list[str]) -> FileChange:
    old_path: str | None = None
    new_path: str | None = None
    status: ChangeStatus = "modified"
    added: list[tuple[int, str]] = []
    removed: list[tuple[int, str]] = []
    old_line = new_line = 0
    in_hunks = False
    for line in block[1:]:
        hunk = _HUNK.match(line)
        if hunk:
            in_hunks = True
            old_line, new_line = int(hunk.group(1)), int(hunk.group(2))
        elif in_hunks and line.startswith("+"):
            added.append((new_line, line[1:]))
            new_line += 1
        elif in_hunks and line.startswith("-"):
            removed.append((old_line, line[1:]))
            old_line += 1
        elif in_hunks:
            continue
        elif line.startswith("--- "):
            old_path = None if line[4:] == "/dev/null" else _strip_prefix(line[4:])
        elif line.startswith("+++ "):
            new_path = None if line[4:] == "/dev/null" else _strip_prefix(line[4:])
        elif line.startswith("rename from "):
            old_path, status = line.removeprefix("rename from "), "renamed"
        elif line.startswith("rename to "):
            new_path = line.removeprefix("rename to ")
        elif line.startswith("new file mode"):
            status = "added"
        elif line.startswith("deleted file mode"):
            status = "deleted"
    if new_path is None and old_path is None:  # a binary file or a mode change: no --- or +++ lines
        new_path = block[0].split(" b/", 1)[-1]
    path = new_path if new_path is not None else str(old_path)
    return FileChange(path, old_path if status == "renamed" else None, status, tuple(added), tuple(removed))


def parse_diff(diff: str) -> tuple[FileChange, ...]:
    return tuple(_file_change(block) for block in _file_blocks(diff))
