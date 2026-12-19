"""What each of a reviewer's turns was spent on: one turn is one request to the model, classed by the first tool call it
made, or as the report when it made none. The classes were drawn from the kernel's December battery runs, so that
reducing turns can be judged class by class and tracked over time (`engine-review classify-turns`):

- `read-change`: a diff (`git diff`, `git show`, `git log -p`) or a changed file, by any tool;
- `read-reference`: a standard, ruling or record of the repository, by the context tool (`read`, `cited-by`, `governs`,
  `reach`, `gather`, `topic`) or by reading the file;
- `read-battery-files`: the battery's own files: the review context, the task, the reviewer definition;
- `re-read`: a file or record this reviewer already read, read again, even another part of it;
- `search`: a search of the repository (`engine-context-retrieval find`, `git grep`, `grep`, `rg`, the search tools);
- `history`: the log without the diff (`git log`, `git blame`);
- `repository-state`: what the checkout holds (`git status`, `git branch`, `git rev-parse`, `git ls-files`, `ls`, `wc`);
- `run-check`: running a tool to check something (`engine-lint`, the tests, other `engine-` tools, `task`, `python`);
- `tool-help`: a `--help` call;
- `report`: writing the findings (a file written, the hand-back, or a turn with no tool call);
- `other`: anything else, kept apart by its signature so a new kind of turn shows up rather than hiding in a class.

Pure.
"""

import json
import re
import shlex
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.review.reading_scope import named_paths, reading_kind

TURN_CLASSES = (
    "read-change",
    "read-reference",
    "read-battery-files",
    "re-read",
    "search",
    "history",
    "repository-state",
    "run-check",
    "tool-help",
    "report",
    "other",
)
_HELP = re.compile(r"(?<!\S)--help(?!\S)")
_SAVED_OUTPUT = re.compile(r"Full output saved to: (\S+)")
_ABSOLUTE_PATH = re.compile(r"(?<![\w.])/[^\s'\"`|;&)]+")
_CHANGE_INTO_ROOT = r"^\s*(?:cd\s+\S+\s*(?:&&|;)\s*)+"
_CONTEXT_READ = ("read", "cited-by", "governs", "reach", "gather", "topic")
_READERS = frozenset({"cat", "sed", "head", "tail", "awk", "nl", "less"})
_SEARCHERS = frozenset({"grep", "rg", "find", "egrep", "ag"})
_STATE = frozenset({"ls", "wc", "pwd", "tree", "stat", "file"})
_STATE_GIT = frozenset({"status", "branch", "rev-parse", "ls-files", "ls-tree", "merge-base", "remote", "worktree", "cat-file"})
_CHECKERS = frozenset({"task", "pytest", "python", "python3", "ruff", "mypy", "ty", "make"})
_SEARCH_TOOLS = frozenset({"Grep", "Glob", "ToolSearch", "WebSearch"})
_REPORT_TOOLS = frozenset({"Write", "Edit", "SubagentHandback", "NotebookEdit"})


@dataclass(frozen=True)
class Turn:
    turn_class: str
    signature: str  # the tool and its first words, with the root left out: what `other` is listed by
    context_tokens: int  # uncached input, cache writes and cache reads
    output_tokens: int


def _input(tool_use: dict[str, Any]) -> dict[str, Any]:
    raw = tool_use.get("input")
    return raw if isinstance(raw, dict) else {}


def _words(command: str) -> list[str]:
    try:
        return shlex.split(command, posix=True)
    except ValueError:
        return command.split()


def _program(words: list[str]) -> list[str]:
    """The words from the program run on: past `uv run [--frozen]`, `uvx` and environment assignments."""
    while words and (words[0] in ("uv", "run", "uvx", "--frozen", "env") or re.fullmatch(r"[A-Z_]+=\S*", words[0])):
        words = words[1:]
    return words


def signature(tool_use: dict[str, Any], root: str) -> str:
    """The tool and the first words of its command, with the root and its `cd` left out and any other absolute path
    replaced by `PATH`, so a signature names no local folder."""
    name = str(tool_use.get("name"))
    command = _input(tool_use).get("command")
    if name != "Bash" or not isinstance(command, str):
        return name
    words = _program(_words(re.sub(_CHANGE_INTO_ROOT, "", command.replace(root, "ROOT"))))
    return _ABSOLUTE_PATH.sub("PATH", " ".join(["Bash", *words[:2]]))[:60]


def _read_targets(tool_use: dict[str, Any], root: str) -> frozenset[str]:
    """What a read names, so a second read of it is known: the repository paths it names, or else the file read or the
    command, such as what the context tool was asked to read."""
    paths = named_paths(tool_use, root)
    if paths:
        return frozenset(paths)
    tool_input = _input(tool_use)
    target = tool_input.get("file_path") if tool_use.get("name") == "Read" else tool_input.get("command")
    return frozenset({re.sub(_CHANGE_INTO_ROOT, "", target).strip()}) if isinstance(target, str) else frozenset()


def call_class(tool_use: dict[str, Any], root: str, changed_paths: frozenset[str]) -> str:
    """The class of one tool call, before re-reading is known."""
    name = tool_use.get("name")
    tool_input = _input(tool_use)
    if name in _REPORT_TOOLS:
        return "report"
    if name in _SEARCH_TOOLS:
        return "search"
    kind, _paths = reading_kind(tool_use, root, changed_paths)
    reading_class = {"change": "read-change", "battery": "read-battery-files", "reference": "read-reference"}.get(kind)
    if name == "Read":
        return reading_class or "other"
    command = tool_input.get("command")
    if name != "Bash" or not isinstance(command, str):
        return "other"
    if _HELP.search(command):
        return "tool-help"
    words = _program(_words(re.sub(_CHANGE_INTO_ROOT, "", command)))
    if words and words[0] == "git" and len(words) > 2 and words[1] == "-C":
        words = ["git", *words[3:]]
    first, second = [*words, "", ""][:2]
    if first == "engine-context-retrieval" or (first == "task" and second == "context"):
        verb = words[2] if first == "task" and len(words) > 3 and words[2] == "--" else second
        verb = words[3] if first == "task" and verb == "--" and len(words) > 3 else verb
        return "search" if verb == "find" else (reading_class if reading_class == "read-change" else "read-reference")
    if kind == "change":
        return "read-change"
    if first == "git":
        if second == "grep":
            return "search"
        if second in ("log", "blame", "shortlog"):
            return "history"
        if second in _STATE_GIT:
            return "repository-state"
    if first in _SEARCHERS:
        return "search"
    if first in _READERS:
        return reading_class or "other"
    if first in _STATE:
        return "repository-state"
    if first.startswith("engine-") or first in _CHECKERS:
        return "run-check"
    return reading_class or "other"


def _tokens(usage: dict[str, Any]) -> tuple[int, int]:
    context = sum(int(usage.get(key) or 0) for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return context, int(usage.get("output_tokens") or 0)


def _saved_outputs(entry: dict[str, Any]) -> dict[str, list[str]]:
    """The files the harness saved outputs too large to return to, by the call that produced each."""
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    saved: dict[str, list[str]] = {}
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and block.get("type") == "tool_result":
            text = block.get("content")
            text = text if isinstance(text, str) else json.dumps(text)
            saved.setdefault(str(block.get("tool_use_id")), []).extend(_SAVED_OUTPUT.findall(text))
    return saved


def classify_turns(lines: Iterable[str], root: str, changed_paths: frozenset[str]) -> list[Turn]:
    """Each request of a transcript, in order, classed by its first tool call. A request written over several lines is
    one turn; reading again a file or record this reviewer already read is a re-read; reading an output the harness saved to a file is
    of the class of the call that produced it."""
    requests: dict[str, tuple[dict[str, dict[str, Any]], dict[str, Any]]] = {}
    saved_by_call: dict[str, list[str]] = {}
    for line in lines:
        entry = json.loads(line)
        message = entry.get("message")
        if entry.get("type") == "user":
            for call_id, paths in _saved_outputs(entry).items():
                saved_by_call.setdefault(call_id, []).extend(paths)
        if entry.get("type") != "assistant" or not isinstance(message, dict):
            continue
        request = str(entry.get("requestId") or message.get("id"))
        calls, usage = requests.setdefault(request, ({}, {}))
        usage.update(message.get("usage") or {})
        for block in message.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                calls.setdefault(str(block.get("id")), block)
    read: set[str] = set()
    saved_class: dict[str, str] = {}
    turns = []
    for calls, usage in requests.values():
        context, output = _tokens(usage)
        if not calls:
            turns.append(Turn("report", "(no tool call)", context, output))
            continue
        classes: dict[str, str] = {}
        for call_id, call in calls.items():
            target = _input(call).get("file_path")
            from_saved = saved_class.get(target) if isinstance(target, str) else None
            classes[call_id] = from_saved or call_class(call, root, changed_paths)
        first_id, first = next(iter(calls.items()))
        turn_class = classes[first_id]
        if turn_class.startswith("read-") and _read_targets(first, root) & read:
            turn_class = "re-read"
        for call_id, call in calls.items():
            if classes[call_id].startswith("read-"):
                read.update(_read_targets(call, root))
            saved_class.update(dict.fromkeys(saved_by_call.get(call_id, ()), classes[call_id]))
        turns.append(Turn(turn_class, signature(first, root), context, output))
    return turns


@dataclass(frozen=True)
class ClassTally:
    turns: int
    context_tokens: int
    output_tokens: int


def tally(turns: Iterable[Turn]) -> dict[str, ClassTally]:
    counts: Counter[str] = Counter()
    context: Counter[str] = Counter()
    output: Counter[str] = Counter()
    for turn in turns:
        counts[turn.turn_class] += 1
        context[turn.turn_class] += turn.context_tokens
        output[turn.turn_class] += turn.output_tokens
    return {name: ClassTally(counts[name], context[name], output[name]) for name in TURN_CLASSES if counts[name]}


def _share(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "0.0%"


def render_turns(turns_by_guardrail: dict[str, list[Turn]], unclassified_shown: int = 10) -> str:
    """Per class: turns, their share, and the share of context and output tokens; then turns by class per guardrail, and
    the commonest signatures of what fell in `other`."""
    every = [turn for turns in turns_by_guardrail.values() for turn in turns]
    whole = tally(every)
    total = ClassTally(len(every), sum(t.context_tokens for t in every), sum(t.output_tokens for t in every))
    lines = ["| Class | Turns | Share of turns | Share of context tokens | Share of output tokens |", "| --- | --- | --- | --- | --- |"]
    for name, counted in whole.items():
        lines.append(
            f"| {name} | {counted.turns:,} | {_share(counted.turns, total.turns)} | "
            f"{_share(counted.context_tokens, total.context_tokens)} | {_share(counted.output_tokens, total.output_tokens)} |"
        )
    lines.append(f"| all | {total.turns:,} | 100% | {total.context_tokens:,} tokens | {total.output_tokens:,} tokens |")
    present = list(whole)
    lines += ["", "| Guardrail | Turns | " + " | ".join(present) + " |", "| --- | --- | " + " | ".join("---" for _ in present) + " |"]
    for guardrail in sorted(turns_by_guardrail):
        own = tally(turns_by_guardrail[guardrail])
        count = sum(counted.turns for counted in own.values())
        cells = [_share(own[name].turns, count) if name in own else "" for name in present]
        lines.append(f"| {guardrail} | {count:,} | " + " | ".join(cells) + " |")
    unclassified = Counter(turn.signature for turn in every if turn.turn_class == "other").most_common(unclassified_shown)
    if unclassified:
        lines += ["", "Commonest turns in `other`, which a new class may be needed for:"]
        lines += [f"- {count:,} of `{signature}`" for signature, count in unclassified]
    return "\n".join(lines) + "\n"
