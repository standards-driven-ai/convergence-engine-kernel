"""A standing measurement in every measured `engine-review report-costs` and `new-run-log`: what a reviewer read, split
between the change and the reference material it judged the change against (standards, rulings, records), counted as
files and approximate tokens.

Each tool result in a reviewer's transcript is placed by the paths its call named, read relative to the reviewed
repository's root as the transcript names it:

- `change`: a changed path, or a diff (`git diff`, `git show`, `git log -p`);
- `battery`: the battery's own files (the review context and task files, the reviewer definitions);
- `reference`: any other file of the repository (standards, rulings and records), or the context tool's answers;
- `other`: anything else (another repository, the web, a command naming no path).

Paths are named absolutely, or relative to the root in a command that changes into it (`cd ROOT`, `git -C ROOT`); a
word that only looks like a path, such as a revision, may be counted as one. An output too large to return whole,
which the harness saves to a file the reviewer then reads, counts as the kind of the call that produced it.

A result naming several paths goes to the first kind in that order that any of them is. Tokens are approximate: the
result's characters divided by four, since the transcripts record no per-result token count. Pure.
"""

import json
import re
import shlex
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.record_kinds import RUN_LOG_READING_KINDS as READING_KINDS

CHARACTERS_PER_TOKEN = 4
BATTERY_PATHS = (".claude/guard-reports/", ".agent-definitions/", ".claude/agents/", ".opencode/")
_DIFF_COMMAND = re.compile(r"\bgit\b[^|;&]*\b(?:diff|show|log\s+[^|;&]*-p)\b")
_REFERENCE_COMMAND = re.compile(r"\bengine-context-retrieval\b|\btask\s+context\b")
_SAVED_OUTPUT = re.compile(r"Full output saved to: (\S+)")
_PATH_INPUTS = ("file_path", "path", "notebook_path")
_RELATIVE_PATH = re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_./-]*(?:/[A-Za-z0-9_.-]+|\.[A-Za-z0-9]+)")


@dataclass(frozen=True)
class ReadingTally:
    files: int
    approximate_tokens: int


def _result_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
    return ""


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


def reading_kind(tool_use: dict[str, Any], root: str, changed_paths: frozenset[str]) -> tuple[str, list[str]]:
    """The kind of reading a tool call is, and the repository paths it names."""
    paths = named_paths(tool_use, root)
    command = tool_use.get("input", {}).get("command") if isinstance(tool_use.get("input"), dict) else None
    if (isinstance(command, str) and _DIFF_COMMAND.search(command)) or any(path in changed_paths for path in paths):
        return "change", paths
    if any(path.startswith(BATTERY_PATHS) for path in paths):
        return "battery", paths
    if paths or (isinstance(command, str) and _REFERENCE_COMMAND.search(command)):
        return "reference", paths
    return "other", paths


def reading_split(lines: list[str], root: str, changed_paths: frozenset[str]) -> dict[str, ReadingTally]:
    """Files and approximate tokens a reviewer read, by kind; each tool call counted once, at its result."""
    calls: dict[str, dict[str, Any]] = {}
    saved_output_kinds: dict[str, str] = {}  # an output too large to return whole, by where the harness saved it
    characters = dict.fromkeys(READING_KINDS, 0)
    files: dict[str, set[str]] = {kind: set() for kind in READING_KINDS}
    counted: set[str] = set()
    for line in lines:
        entry = json.loads(line)
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                calls.setdefault(str(block.get("id")), block)
            elif block.get("type") == "tool_result" and str(block.get("tool_use_id")) in calls:
                call_id = str(block.get("tool_use_id"))
                if call_id in counted:
                    continue
                counted.add(call_id)
                kind, paths = reading_kind(calls[call_id], root, changed_paths)
                tool_input = calls[call_id].get("input")
                saved = tool_input.get("file_path") if isinstance(tool_input, dict) else None
                kind = saved_output_kinds.get(saved, kind) if isinstance(saved, str) else kind
                text = _result_text(block.get("content"))
                saved_output_kinds.update(dict.fromkeys(_SAVED_OUTPUT.findall(text), kind))
                characters[kind] += len(text)
                files[kind].update(path for path in paths if path != ".")
    return {kind: ReadingTally(len(files[kind]), characters[kind] // CHARACTERS_PER_TOKEN) for kind in READING_KINDS}
