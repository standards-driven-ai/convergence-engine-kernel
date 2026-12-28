"""A standing measurement in every measured `engine-review report-costs` and `new-run-log`: what a reviewer read, split
between the change and the reference material it judged the change against (standards, rulings, records), counted as
files and approximate tokens.

Each tool result in a reviewer's transcript is placed by the class its call has under `registry:turn-classes`, so what
a command does decides before the paths it names, as it does for turns:

- `change`: reading or listing the change (`read-change`, `list-change`);
- `battery`: the battery's own files (`read-battery-files`);
- `reference`: the material the change is judged against, read or searched (`read-reference`, `search`);
- `other`: anything else: history, the checkout's state, checks, tool help, the report, another repository, the web.

An output too large to return whole, which the harness saves to a file the reviewer then reads, counts as the kind of
the call that produced it, or as `other` when that call is not in the transcript. Tokens are approximate: the result's
characters divided by four, since the transcripts record no per-result token count. Pure, apart from the turn classes
reading their registry.
"""

import json
import re
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.record_kinds import RUN_LOG_READING_KINDS as READING_KINDS
from convergence_engine_kernel.review.tool_call_paths import named_paths
from convergence_engine_kernel.review.turn_classes import (
    LIST_CHANGE,
    READ_BATTERY_FILES,
    READ_CHANGE,
    READ_REFERENCE,
    SEARCH,
    call_class,
)

CHARACTERS_PER_TOKEN = 4
_SAVED_OUTPUT = re.compile(r"Full output saved to: (\S+)")
_KIND_OF_CLASS = {
    READ_CHANGE: "change",
    LIST_CHANGE: "change",
    READ_BATTERY_FILES: "battery",
    READ_REFERENCE: "reference",
    SEARCH: "reference",
}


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


def reading_kind(tool_use: dict[str, Any], root: str, changed_paths: frozenset[str]) -> tuple[str, list[str]]:
    """The kind of reading a tool call is, by its turn class, and the repository paths it names."""
    return _KIND_OF_CLASS.get(call_class(tool_use, root, changed_paths), "other"), named_paths(tool_use, root)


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
                named = " ".join(str(tool_input.get(key, "")) for key in ("file_path", "command")) if isinstance(tool_input, dict) else ""
                kind = next((saved_kind for saved, saved_kind in saved_output_kinds.items() if saved in named), kind)
                text = _result_text(block.get("content"))
                saved_output_kinds.update(dict.fromkeys(_SAVED_OUTPUT.findall(text), kind))
                characters[kind] += len(text)
                files[kind].update(path for path in paths if path != ".")
    return {kind: ReadingTally(len(files[kind]), characters[kind] // CHARACTERS_PER_TOKEN) for kind in READING_KINDS}
