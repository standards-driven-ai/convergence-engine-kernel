"""Unified diffs between two texts of one file: pure, so every tool that shows what changed shows it the same way."""

import difflib


def unified_diff(earlier: str, later: str, earlier_label: str, later_label: str) -> str:
    """A unified diff from the earlier text to the later one; empty when they are the same."""
    lines = difflib.unified_diff(earlier.splitlines(keepends=True), later.splitlines(keepends=True), earlier_label, later_label)
    return "".join(line if line.endswith("\n") else line + "\n" for line in lines)


def commit_diff(path: str, commit: str, before: str | None, after: str | None) -> str:
    """What one commit did to a file: a diff from its first parent's text to its own, an absent side read as empty."""
    diff = unified_diff(before or "", after or "", f"{path} before {commit}", f"{path} at {commit}")
    return diff or f"{path} at {commit}: unchanged\n"


def changed_lines(before: str | None, after: str | None) -> tuple[frozenset[str], frozenset[str]]:
    """The lines a change from one text to another removed and added. Pure."""
    removed: set[str] = set()
    added: set[str] = set()
    earlier, later = (before or "").splitlines(), (after or "").splitlines()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, earlier, later, autojunk=False).get_opcodes():
        if tag != "equal":
            removed.update(earlier[i1:i2])
            added.update(later[j1:j2])
    return frozenset(removed), frozenset(added)


def without_hunks_made_by(diff: str, removed: frozenset[str], added: frozenset[str]) -> tuple[str, int]:
    """A unified diff without each hunk whose every removed line is among `removed` and every added line among `added`:
    the hunks another change (a migration) made alone. Returns the diff kept, its file header dropped when no hunk is
    left, and how many hunks were dropped. A hunk mixing other lines is kept whole. Pure."""
    header: list[str] = []
    hunks: list[list[str]] = []
    for line in diff.splitlines(keepends=True):
        if line.startswith("@@"):
            hunks.append([line])
        elif hunks:
            hunks[-1].append(line)
        else:
            header.append(line)
    kept = [hunk for hunk in hunks if not _made_by(hunk, removed, added)]
    dropped = len(hunks) - len(kept)
    if not kept:
        return "", dropped
    return "".join(header + [line for hunk in kept for line in hunk]), dropped


def _made_by(hunk: list[str], removed: frozenset[str], added: frozenset[str]) -> bool:
    minus = [line[1:].rstrip("\n") for line in hunk[1:] if line.startswith("-")]
    plus = [line[1:].rstrip("\n") for line in hunk[1:] if line.startswith("+")]
    return bool(minus or plus) and all(line in removed for line in minus) and all(line in added for line in plus)
