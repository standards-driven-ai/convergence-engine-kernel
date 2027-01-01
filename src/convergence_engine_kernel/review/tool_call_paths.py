"""The repository paths a reviewer's tool call names, read relative to the reviewed repository's root as the transcript
names it, and where the battery's own files live: what the turn classes and the reading split both place calls by.

Paths are named absolutely, or relative to the root in a command that changes into it (`cd ROOT`, `git -C ROOT`); a word
that only looks like a path, such as a revision, may be counted as one. Pure.
"""

import re
import shlex
from typing import Any

HELP_FLAG = re.compile(r"(?<!\S)--help(?!\S)")  # a command asking a tool how to use it
SAVED_OUTPUT = re.compile(r"Full output saved to: (\S+)")  # where the harness says it saved an answer too long to return
BATTERY_PATHS = (".claude/guard-reports/", ".agent-definitions/", ".claude/agents/", ".opencode/")
_PATH_INPUTS = ("file_path", "path", "notebook_path")
_RELATIVE_PATH = re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_./-]*(?:/[A-Za-z0-9_.-]+|\.[A-Za-z0-9]+)")


def _relative_paths(command: str) -> list[str]:
    """The words of a command that look like paths relative to where it runs: with a slash or an extension, no option."""
    try:
        words = shlex.split(command, comments=False, posix=True)
    except ValueError:
        words = command.split()
    return [
        word.removeprefix("./")
        for word in words
        if _RELATIVE_PATH.fullmatch(word) and not word.startswith(("/", "-", "~")) and "://" not in word
    ]


def named_paths(tool_use: dict[str, Any], root: str) -> list[str]:
    """The repository paths a tool call names, relative to the root; `.` for the root itself. A command that changes into
    the root (`cd ROOT`, `git -C ROOT`) names, besides, the relative paths it gives."""
    raw = tool_use.get("input")
    tool_input: dict[str, Any] = raw if isinstance(raw, dict) else {}
    texts = [str(tool_input[key]) for key in _PATH_INPUTS if isinstance(tool_input.get(key), str)]
    command = tool_input.get("command") if isinstance(tool_input.get("command"), str) else None
    if command is not None:
        texts.append(command)
    bare_root = root.rstrip("/")
    prefix = bare_root + "/"
    found = []
    for text in texts:
        found += [match.group(1) for match in re.finditer(re.escape(prefix) + r"([^\s'\"`|;&)]+)", text)]
        if text.rstrip("/") == bare_root:
            found.append(".")
    if command is not None and re.search(r"(?:\bcd|\bgit\s+-C)\s+['\"]?" + re.escape(bare_root) + r"/?['\"]?(?=[\s;&|]|$)", command):
        found += [path for path in _relative_paths(command) if path not in found]
    return found
