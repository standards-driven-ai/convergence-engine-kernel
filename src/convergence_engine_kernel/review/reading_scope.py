"""An experiment (`--reading-scope` on `engine-review report-costs` and `new-run-log`): what a reviewer read, split
between the change and the reference material it judged the change against (standards, rulings, records), counted as
files and approximate tokens.

Each tool result in a reviewer's transcript is placed by the paths its call named, read relative to the reviewed
repository's root as the transcript names it:

- `change`: a changed path, or a diff (`git diff`, `git show`, `git log -p`);
- `battery`: the battery's own files (the review context and task files, the reviewer definitions);
- `reference`: any other file of the repository: standards, rulings and records;
- `other`: anything else (another repository, the web, a command naming no path).

A result naming several paths goes to the first kind in that order that any of them is. Tokens are approximate: the
result's characters divided by four, since the transcripts record no per-result token count. Pure.
"""

import json
import re
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.record_kinds import RUN_LOG_READING_KINDS as READING_KINDS

CHARACTERS_PER_TOKEN = 4
BATTERY_PATHS = (".claude/guard-reports/", ".agent-definitions/", ".claude/agents/", ".opencode/")
_DIFF_COMMAND = re.compile(r"\bgit\b[^|;&]*\b(?:diff|show|log\s+[^|;&]*-p)\b")
_PATH_INPUTS = ("file_path", "path", "notebook_path")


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


def named_paths(tool_use: dict[str, Any], root: str) -> list[str]:
    """The repository paths a tool call names, relative to the root; `.` for the root itself."""
    raw = tool_use.get("input")
    tool_input: dict[str, Any] = raw if isinstance(raw, dict) else {}
    texts = [str(tool_input[key]) for key in _PATH_INPUTS if isinstance(tool_input.get(key), str)]
    if isinstance(tool_input.get("command"), str):
        texts.append(tool_input["command"])
    prefix = root.rstrip("/") + "/"
    found = []
    for text in texts:
        found += [match.group(1) for match in re.finditer(re.escape(prefix) + r"([^\s'\"`|;&)]+)", text)]
        if text.rstrip("/") == root.rstrip("/"):
            found.append(".")
    return found


def reading_kind(tool_use: dict[str, Any], root: str, changed_paths: frozenset[str]) -> tuple[str, list[str]]:
    """The kind of reading a tool call is, and the repository paths it names."""
    paths = named_paths(tool_use, root)
    command = tool_use.get("input", {}).get("command") if isinstance(tool_use.get("input"), dict) else None
    if (isinstance(command, str) and _DIFF_COMMAND.search(command)) or any(path in changed_paths for path in paths):
        return "change", paths
    if any(path.startswith(BATTERY_PATHS) for path in paths):
        return "battery", paths
    return ("reference", paths) if paths else ("other", paths)


def reading_split(lines: list[str], root: str, changed_paths: frozenset[str]) -> dict[str, ReadingTally]:
    """Files and approximate tokens a reviewer read, by kind; each tool call counted once, at its result."""
    calls: dict[str, dict[str, Any]] = {}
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
                characters[kind] += len(_result_text(block.get("content")))
                files[kind].update(path for path in paths if path != ".")
    return {kind: ReadingTally(len(files[kind]), characters[kind] // CHARACTERS_PER_TOKEN) for kind in READING_KINDS}
