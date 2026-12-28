"""What each of a reviewer's turns was spent on: one turn is one request to the model, classed by the first tool call it
made, or as the report when it made none (`engine-review classify-turns`, and each reviewer's `turns_by_class` in a run
log).

The classes, what each means and the order their rules apply in live in `registry:turn-classes`, the one home they are
explained from; this module applies those rules. What a command does decides before the paths it names. Pure, apart
from reading the registry.
"""

import json
import re
import shlex
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import cache
from itertools import pairwise
from typing import Any

from convergence_engine_kernel.kernel_data import read_turn_classes
from convergence_engine_kernel.review.tool_call_paths import BATTERY_PATHS, named_paths

READ_CHANGE, LIST_CHANGE, READ_REFERENCE, READ_BATTERY_FILES = "read-change", "list-change", "read-reference", "read-battery-files"
READ_SAVED_OUTPUT, RE_READ, SEARCH, HISTORY = "read-saved-output", "re-read", "search", "history"
REPOSITORY_STATE, RUN_CHECK, TOOL_HELP, REPORT, OTHER = "repository-state", "run-check", "tool-help", "report", "other"
READING_CLASSES = frozenset({READ_CHANGE, READ_REFERENCE, READ_BATTERY_FILES, READ_SAVED_OUTPUT})  # those a second read makes a re-read

_HELP = re.compile(r"(?<!\S)--help(?!\S)")
_SAVED_OUTPUT = re.compile(r"Full output saved to: (\S+)")
_SAVED_OUTPUT_FILE = re.compile(r"/tool-results/[^/\s'\"`|;&)]+")  # where the harness saves an answer too long to return
_ABSOLUTE_PATH = re.compile(r"(?<![\w.])/[^\s'\"`|;&)]+")
_CHANGE_INTO_ROOT = r"^\s*(?:cd\s+\S+\s*(?:&&|;)\s*)+"
_REVISION_PATH = re.compile(r"^[^-:\s][^:\s]*:(?P<path>[^:\s]+)$")  # `git show REVISION:PATH`
_JOINERS = frozenset({"&&", "||", ";", "|", "&", ";;", "|&"})
_GIVES_WAY = frozenset({"cd", "echo", "printf", "export", "set", "true"})
_LIST_OPTIONS = ("--stat", "--name-only", "--name-status", "--numstat", "--shortstat", "--summary", "--dirstat")
_PATCH_OPTIONS = frozenset({"-p", "-u", "--patch", "--patch-with-stat"})
_CONTEXT_SEARCH = "find"
_READERS = frozenset({"cat", "sed", "head", "tail", "awk", "nl", "less", "more", "bat"})
_SEARCHERS = frozenset({"grep", "rg", "find", "egrep", "fgrep", "ag"})
_STATE = frozenset({"ls", "wc", "pwd", "tree", "stat", "file", "du"})
_STATE_GIT = frozenset({"status", "branch", "rev-parse", "ls-files", "ls-tree", "merge-base", "remote", "worktree", "cat-file", "rev-list"})
_HISTORY_GIT = frozenset({"log", "blame", "shortlog", "reflog", "whatchanged"})
_CHECKERS = frozenset({"task", "pytest", "python", "python3", "ruff", "mypy", "ty", "make"})
_SEARCH_TOOLS = frozenset({"Grep", "Glob", "ToolSearch", "WebSearch"})
_REPORT_TOOLS = frozenset({"Write", "Edit", "SubagentHandback", "NotebookEdit"})


@cache
def class_parents() -> dict[str, str | None]:
    """Each class in `registry:turn-classes`, in its order, with the class it is part of."""
    return read_turn_classes()


def top_class(turn_class: str) -> str:
    return class_parents().get(turn_class) or turn_class


@dataclass(frozen=True)
class Turn:
    turn_class: str
    signature: str  # the tool and its first words, with the root left out: what a class is looked inside by
    context_tokens: int  # uncached input, cache writes and cache reads
    output_tokens: int
    saved_from: str | None = None  # for a read of a saved output, the class of the call that produced it


def _input(tool_use: dict[str, Any]) -> dict[str, Any]:
    raw = tool_use.get("input")
    return raw if isinstance(raw, dict) else {}


def _segments(command: str) -> list[list[str]]:
    """The words of each part of a shell command, the parts split where `&&`, `||`, `;` or `|` join them."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        tokens = command.split()
    segments: list[list[str]] = [[]]
    for token in tokens:
        if token in _JOINERS:
            segments.append([])
        else:
            segments[-1].append(token)
    return [segment for segment in segments if segment]


def _program(words: list[str]) -> list[str]:
    """The words from the program run on: past `uv run [--frozen]`, `uvx`, environment assignments and `git -C PATH`."""
    while words and (words[0] in ("uv", "run", "uvx", "--frozen", "env") or re.fullmatch(r"[A-Za-z_]\w*=\S*", words[0])):
        words = words[1:]
    if len(words) > 2 and words[0] == "git" and words[1] == "-C":
        words = ["git", *words[3:]]
    return words


def _deciding_part(command: str) -> list[str]:
    """The part of a command that decides its class: the first, unless it only moves into a folder, prints, or checks the
    checkout's state."""
    parts = [_program(segment) for segment in _segments(command)]
    parts = [part for part in parts if part] or [[]]
    for part in parts[:-1]:
        if not _only_moves_prints_or_checks_state(part):
            return part
    return parts[-1]


def _only_moves_prints_or_checks_state(words: list[str]) -> bool:
    return words[0] in _GIVES_WAY or words[0] in _STATE or (words[0] == "git" and len(words) > 1 and words[1] in _STATE_GIT)


def signature(tool_use: dict[str, Any], root: str) -> str:
    """The tool, the first two words of the deciding part of its command and the options after them, with the root left
    out and any other absolute path replaced by `PATH`, so a signature names no local folder."""
    name = str(tool_use.get("name"))
    command = _input(tool_use).get("command")
    if name != "Bash" or not isinstance(command, str):
        return name
    words = _deciding_part(command.replace(root, "ROOT"))
    options = [word for word in words[2:8] if word.startswith("-")]
    return _ABSOLUTE_PATH.sub("PATH", " ".join(["Bash", *words[:2], *options]))[:60]


def _revision_paths(command: str) -> list[str]:
    """The repository paths a command names as `REVISION:PATH`, as `git show` reads a file at a revision."""
    return [match["path"] for part in _segments(command) for word in part if (match := _REVISION_PATH.match(word))]


def _read_targets(tool_use: dict[str, Any], root: str) -> frozenset[str]:
    """What a read names, so a second read of it is known: the repository paths it names, or else the file read or the
    command, such as what the context tool was asked to read."""
    command = _input(tool_use).get("command")
    saved = _SAVED_OUTPUT_FILE.search(f"{_input(tool_use).get('file_path', '')} {command or ''}")
    if saved:
        return frozenset({saved.group()})
    paths = [*named_paths(tool_use, root), *(_revision_paths(command) if isinstance(command, str) else ())]
    if paths:
        return frozenset(paths)
    tool_input = _input(tool_use)
    target = tool_input.get("file_path") if tool_use.get("name") == "Read" else command
    return frozenset({re.sub(_CHANGE_INTO_ROOT, "", target).strip()}) if isinstance(target, str) else frozenset()


def _by_what_is_read(paths: Sequence[str], changed_paths: frozenset[str]) -> str | None:
    """A read's class by the paths it names: the change, the battery's own files, or other files of the repository."""
    if any(path in changed_paths for path in paths):
        return READ_CHANGE
    if any(path.startswith(BATTERY_PATHS) for path in paths):
        return READ_BATTERY_FILES
    return READ_REFERENCE if paths else None


def _git_class(words: list[str], paths: Sequence[str], changed_paths: frozenset[str]) -> str:
    subcommand, rest = words[1] if len(words) > 1 else "", words[2:]
    lists_only = any(word.startswith(_LIST_OPTIONS) for word in rest)
    if subcommand == "grep":
        return SEARCH
    if subcommand == "log":
        if _PATCH_OPTIONS & set(rest):
            return READ_CHANGE
        return LIST_CHANGE if any(".." in word and not word.startswith("-") for word in rest) else HISTORY
    if subcommand in _HISTORY_GIT:
        return HISTORY
    if subcommand == "diff":
        return LIST_CHANGE if lists_only else READ_CHANGE
    if subcommand == "show":
        revision_paths = [match["path"] for word in rest if (match := _REVISION_PATH.match(word))]
        if revision_paths:
            return _by_what_is_read(revision_paths, changed_paths) or OTHER
        return LIST_CHANGE if lists_only else READ_CHANGE
    if subcommand in _STATE_GIT:
        return REPOSITORY_STATE
    return _by_what_is_read(paths, changed_paths) or OTHER


def _command_class(command: str, paths: Sequence[str], changed_paths: frozenset[str]) -> str:
    """A shell command's class, by what its deciding part does before the paths it names."""
    if _HELP.search(command):
        return TOOL_HELP
    words = _deciding_part(command)
    first, second = [*words, "", ""][:2]
    if first == "engine-context-retrieval" or (first == "task" and second == "context"):
        verbs = [word for word in words[1:] if word not in ("context", "--")]
        if verbs and verbs[0] == _CONTEXT_SEARCH:
            return SEARCH
        return READ_CHANGE if _by_what_is_read(paths, changed_paths) == READ_CHANGE else READ_REFERENCE
    if first == "git":
        return _git_class(words, paths, changed_paths)
    if first in _SEARCHERS:
        return SEARCH
    if first in _READERS:
        return _by_what_is_read(paths, changed_paths) or OTHER
    if first in _STATE:
        return REPOSITORY_STATE
    if first.startswith("engine-") or first in _CHECKERS:
        return RUN_CHECK
    return _by_what_is_read(paths, changed_paths) or OTHER


def _reads_saved_output(text: str, saved_outputs: frozenset[str]) -> bool:
    """Whether a path or command names an output the harness saved: one seen saved in this transcript, or any file in the
    folder the harness saves them to."""
    return any(saved in text for saved in saved_outputs) or _SAVED_OUTPUT_FILE.search(text) is not None


def call_class(tool_use: dict[str, Any], root: str, changed_paths: frozenset[str], saved_outputs: frozenset[str] = frozenset()) -> str:
    """The class of one tool call, before re-reading is known (`registry:turn-classes` § How a Turn Is Classed)."""
    name = tool_use.get("name")
    tool_input = _input(tool_use)
    if name in _REPORT_TOOLS:
        return REPORT
    if name in _SEARCH_TOOLS:
        return SEARCH
    if name == "Read":
        if _reads_saved_output(str(tool_input.get("file_path")), saved_outputs):
            return READ_SAVED_OUTPUT
        return _by_what_is_read(named_paths(tool_use, root), changed_paths) or OTHER
    command = tool_input.get("command")
    if name != "Bash" or not isinstance(command, str):
        return OTHER
    words = _deciding_part(command)
    if words and words[0] in _READERS and _reads_saved_output(" ".join(words), saved_outputs):
        return READ_SAVED_OUTPUT
    return _command_class(command, [*named_paths(tool_use, root), *_revision_paths(command)], changed_paths)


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


def _requests(lines: Iterable[str]) -> tuple[list[tuple[dict[str, dict[str, Any]], dict[str, Any]]], dict[str, list[str]]]:
    """Each request of a transcript in order, with its tool calls by ID and its usage; and the saved outputs by call."""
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
        calls, usage = requests.setdefault(str(entry.get("requestId") or message.get("id")), ({}, {}))
        usage.update(message.get("usage") or {})
        for block in message.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                calls.setdefault(str(block.get("id")), block)
    return list(requests.values()), saved_by_call


def _producing_class(tool_use: dict[str, Any], saved_class: dict[str, str]) -> str | None:
    """For a read of a saved output, the class of the call whose output it is, when this transcript saw it saved."""
    text = " ".join(str(_input(tool_use).get(key, "")) for key in ("file_path", "command"))
    return next((turn_class for saved, turn_class in saved_class.items() if saved in text), None)


def classify_turns(lines: Iterable[str], root: str, changed_paths: frozenset[str]) -> list[Turn]:
    """Each request of a transcript, in order, classed by its first tool call. A request written over several lines is
    one turn; a read of a file or record this reviewer already read, any part of it, is a re-read."""
    requests, saved_by_call = _requests(lines)
    read: set[str] = set()
    saved_class: dict[str, str] = {}  # each saved output, by the class of the call that produced it
    turns = []
    for calls, usage in requests:
        context, output = _tokens(usage)
        if not calls:
            turns.append(Turn(REPORT, "(no tool call)", context, output))
            continue
        classes = {call_id: call_class(call, root, changed_paths, frozenset(saved_class)) for call_id, call in calls.items()}
        first_id, first = next(iter(calls.items()))
        turn_class = classes[first_id]
        if turn_class in READING_CLASSES and _read_targets(first, root) & read:
            turn_class = RE_READ
        saved_from = _producing_class(first, saved_class) if turn_class == READ_SAVED_OUTPUT else None
        for call_id, call in calls.items():
            if classes[call_id] in READING_CLASSES:
                read.update(_read_targets(call, root))
            saved_class.update(dict.fromkeys(saved_by_call.get(call_id, ()), classes[call_id]))
        turns.append(Turn(turn_class, signature(first, root), context, output, saved_from))
    return turns


def _in_a_row(classes: Sequence[str]) -> Counter[str]:
    """For each class, how many of its turns follow a turn of the same class."""
    return Counter(later for earlier, later in pairwise(classes) if earlier == later)


def turns_by_class(turns: Sequence[Turn]) -> dict[str, dict[str, int]]:
    """A reviewer's `turns_by_class` in a run log: per class, in the registry's order, its turns and how many of them
    followed a turn of the same class; each turn under its most specific class."""
    counts = Counter(turn.turn_class for turn in turns)
    in_a_row = _in_a_row([turn.turn_class for turn in turns])
    return {name: {"turns": counts[name], "in_a_row": in_a_row[name]} for name in class_parents() if counts[name]}


@dataclass(frozen=True)
class ReviewerTurns:
    guardrail: str
    model: str
    turns: tuple[Turn, ...]


def _share(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "0.0%"


def _per(part: int, reviewers: int) -> str:
    return f"{part / reviewers:.2f}" if reviewers else "0"


@dataclass(frozen=True)
class _ClassFigures:
    turns: int
    in_a_row: int
    context_tokens: int
    output_tokens: int


def _figures(reviewers: Sequence[ReviewerTurns]) -> dict[str, _ClassFigures]:
    """Every class's figures, each turn counted under its own class and, for a subclass, under its parent too; turns in a
    row are counted within each reviewer, and for a parent across its subclasses."""
    parents = {parent for parent in class_parents().values() if parent}
    turns, in_a_row, context, output = Counter[str](), Counter[str](), Counter[str](), Counter[str]()
    for reviewer in reviewers:
        own = [turn.turn_class for turn in reviewer.turns]
        leaf, rolled_up = _in_a_row(own), _in_a_row([top_class(name) for name in own])
        in_a_row.update({name: (rolled_up if name in parents else leaf)[name] for name in class_parents()})
        for turn in reviewer.turns:
            for name in {turn.turn_class, top_class(turn.turn_class)}:
                turns[name] += 1
                context[name] += turn.context_tokens
                output[name] += turn.output_tokens
    return {name: _ClassFigures(turns[name], in_a_row[name], context[name], output[name]) for name in class_parents() if turns[name]}


def _class_table(reviewers: Sequence[ReviewerTurns]) -> list[str]:
    every = [turn for reviewer in reviewers for turn in reviewer.turns]
    total = _ClassFigures(
        len(every),
        sum(_in_a_row([turn.turn_class for turn in reviewer.turns]).total() for reviewer in reviewers),
        sum(turn.context_tokens for turn in every),
        sum(turn.output_tokens for turn in every),
    )
    count = len(reviewers)
    lines = [
        "| Class | Turns | Turns per reviewer | Share of turns | Same class in a row | Share of context tokens | Share of output tokens |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, figures in _figures(reviewers).items():
        label = name if top_class(name) == name else f"{name} (part of {top_class(name)})"
        lines.append(
            f"| {label} | {figures.turns:,} | {_per(figures.turns, count)} | {_share(figures.turns, total.turns)} | "
            f"{_share(figures.in_a_row, figures.turns)} | {_share(figures.context_tokens, total.context_tokens)} | "
            f"{_share(figures.output_tokens, total.output_tokens)} |"
        )
    lines.append(
        f"| all, {count:,} reviewers | {total.turns:,} | {_per(total.turns, count)} | 100% | {_share(total.in_a_row, total.turns)} | "
        f"{total.context_tokens:,} tokens | {total.output_tokens:,} tokens |"
    )
    return lines


def _guardrail_table(reviewers: Sequence[ReviewerTurns]) -> list[str]:
    """Per guardrail, with the models its reviewers ran on, since models may spend turns differently."""
    present = [name for name in _figures(reviewers) if top_class(name) == name]
    lines = [
        "| Guardrail | Models | Reviewers | Turns | Turns per reviewer | Same class in a row | Context tokens per reviewer | "
        + " | ".join(present)
        + " |",
        "| --- | --- | --- | --- | --- | --- | --- | " + " | ".join("---" for _ in present) + " |",
    ]
    for guardrail in sorted({reviewer.guardrail for reviewer in reviewers}):
        own = [reviewer for reviewer in reviewers if reviewer.guardrail == guardrail]
        turns = [turn for reviewer in own for turn in reviewer.turns]
        in_a_row = sum(_in_a_row([turn.turn_class for turn in reviewer.turns]).total() for reviewer in own)
        figures = _figures(own)
        models = ", ".join(f"{model} ({n})" for model, n in sorted(Counter(reviewer.model for reviewer in own).items()))
        cells = [_per(figures[name].turns, len(own)) if name in figures else "" for name in present]
        lines.append(
            f"| {guardrail} | {models} | {len(own)} | {len(turns):,} | {_per(len(turns), len(own))} | {_share(in_a_row, len(turns))} | "
            f"{sum(turn.context_tokens for turn in turns) // max(len(own), 1):,} | " + " | ".join(cells) + " |"
        )
    return lines


def render_turns(reviewers: Sequence[ReviewerTurns], inside: Sequence[str] = (OTHER,), shown: int = 10) -> str:
    """Per class (a parent's row includes its subclasses): turns, turns per reviewer, share, same class in a row, and the
    share of context and output tokens; then per guardrail; what saved outputs followed; and the commonest turns inside
    each class asked for (`other` by default), so a class that hides two kinds of work shows up."""
    lines = [*_class_table(reviewers), "", "Per guardrail (each class as turns per reviewer):", "", *_guardrail_table(reviewers)]
    every = [turn for reviewer in reviewers for turn in reviewer.turns]
    followed = Counter(turn.saved_from for turn in every if turn.turn_class == READ_SAVED_OUTPUT and turn.saved_from)
    if followed:
        lines += ["", f"`{READ_SAVED_OUTPUT}` followed: " + ", ".join(f"{name} {count:,}" for name, count in followed.most_common())]
    for name in inside:
        signatures = Counter(turn.signature for turn in every if name in (turn.turn_class, top_class(turn.turn_class)))
        if signatures:
            lines += ["", f"Commonest turns in `{name}`:"]
            lines += [f"- {count:,} of `{signature}`" for signature, count in signatures.most_common(shown)]
    return "\n".join(lines) + "\n"
