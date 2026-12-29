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
