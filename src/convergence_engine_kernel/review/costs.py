"""What a battery run cost, read from the agent harness's own transcripts rather than tallied by an agent.

Claude Code keeps each session's subagents under `{config dir}/projects/{project}/{session}/subagents/`: a
`.meta.json` naming the agent type and a `.jsonl` transcript whose assistant messages carry usage. One API request
is written as several transcript lines repeating the same usage, so each request is counted once, by its
`requestId` (or, without one, its message ID). That is the harness's own layout as the first engine built observed
it (2026-10-25), not a documented interface: if a report comes back empty after a harness update, check the layout
first. A session started in a folder above the repository is filed under that folder's project, so a session is looked
for under the repository's main checkout and each folder above it.

A reviewer is known by its guardrail, whatever agent type ran it: the battery tags each reviewer's task description
`guard:{guardrail}`, and an agent whose type is a generated reviewer's (`guard-{guardrail}`, or a blind reader's
`guard-{guardrail}-reader-{letter}`) is known by its type. Only counts, models, effort and durations leave this module:
never a description, a session ID or a path.

Fresh tokens are uncached input, cache writes (5-minute and 1-hour lifetimes, kept apart as the usage records them)
and output; cached tokens are cache reads. A usage without the lifetime split counts its cache writes as 5-minute.
Measuring is an advanced opt-in (`decision:2026-11-26-measurement-is-an-advanced-opt-in`): nothing runs
this unless asked.
"""

import json
import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path
from typing import Any

from convergence_engine_kernel.record_kinds import RUN_LOG_TOKEN_COUNTS
from convergence_engine_kernel.review.reading_scope import ReadingTally, reading_split
from convergence_engine_kernel.review.tool_call_paths import HELP_FLAG
from convergence_engine_kernel.review.turn_classes import Turn, classify_turns, turns_by_class

CONFIG_DIRECTORY_VARIABLE = "CLAUDE_CONFIG_DIR"  # the harness's own variable, naming where it keeps its transcripts
GUARD_PREFIX = "guard-"
_GUARD_TAG = re.compile(r"(?<!\S)guard:(?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*)(?!\S)")
_READER_SUFFIX = re.compile(r"-reader-[a-z]$")


@dataclass(frozen=True)
class Usage:
    """One API request's tokens, by kind."""

    input_tokens: int = 0
    cache_write_5m_tokens: int = 0
    cache_write_1h_tokens: int = 0
    cache_read_tokens: int = 0
    output_tokens: int = 0

    @property
    def context_tokens(self) -> int:
        """Everything the request was given: uncached input, cache writes and cache reads."""
        return self.input_tokens + self.cache_write_5m_tokens + self.cache_write_1h_tokens + self.cache_read_tokens


@dataclass(frozen=True)
class AgentRun:
    agent: str
    description: str
    model: str
    requests: int
    input_tokens: int
    cache_write_5m_tokens: int
    cache_write_1h_tokens: int
    cache_read_tokens: int
    output_tokens: int
    started: datetime
    finished: datetime
    guardrail: str | None = None  # the guardrail it reviewed for; None for any other agent
    effort: str | None = None  # the effort level, where the harness records it
    first_request_tokens: int = 0  # the context of its first request: the fixed cost of loading it
    tool_calls: int = 0
    help_calls: int = 0  # shell commands that asked a tool for its `--help`
    activity: tuple[datetime, ...] = ()  # every moment its transcript records, for elapsed and paused time
    reading: dict[str, ReadingTally] | None = None  # the reading-scope split, when the change is known
    turns: tuple[Turn, ...] | None = None  # each request, classed by what it was spent on, when the change is known

    @property
    def cache_write_tokens(self) -> int:
        return self.cache_write_5m_tokens + self.cache_write_1h_tokens

    @property
    def fresh_tokens(self) -> int:
        """Tokens paid at full or write price: uncached input, cache writes, output."""
        return self.input_tokens + self.cache_write_tokens + self.output_tokens

    @property
    def total_tokens(self) -> int:
        return self.fresh_tokens + self.cache_read_tokens

    @property
    def seconds(self) -> float:
        return (self.finished - self.started).total_seconds()

    @property
    def is_reviewer(self) -> bool:
        return self.guardrail is not None or self.agent.startswith(GUARD_PREFIX)


def guardrail_of(meta: dict[str, Any]) -> str | None:
    """The guardrail an agent reviewed for: its description's `guard:{guardrail}` tag, else a generated reviewer's type."""
    tag = _GUARD_TAG.search(str(meta.get("description", "")))
    if tag:
        return tag["slug"]
    agent_type = str(meta.get("agentType", ""))
    if not agent_type.startswith(GUARD_PREFIX):
        return None
    return _READER_SUFFIX.sub("", agent_type.removeprefix(GUARD_PREFIX)) or None


def config_directory() -> Path:
    value = os.environ.get(CONFIG_DIRECTORY_VARIABLE)
    return Path(value).expanduser() if value else Path.home() / ".claude"


def project_directory(config_dir: Path, project_root: Path) -> Path:
    return config_dir / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project_root.resolve()))


def project_directories(config_dir: Path, project_root: Path) -> list[Path]:
    """The harness's project folders a session about this repository may be filed under: its own, then each folder above it."""
    resolved = project_root.resolve()
    candidates = [project_directory(config_dir, folder) for folder in (resolved, *resolved.parents)]
    return [candidate for candidate in candidates if candidate.is_dir()]


def latest_session(project_dir: Path) -> str | None:
    sessions = sorted(project_dir.glob("*.jsonl"), key=lambda path: path.stat().st_mtime, reverse=True)
    return sessions[0].stem if sessions else None


def session_directory(config_dir: Path, project_root: Path, session: str | None) -> Path | None:
    """The named session's folder, else the latest session's among the repository's project folders; None when none is
    found. A session named is looked for in every project folder after the repository's own, since a session started
    anywhere may run a battery here; only reviewers whose transcript names the repository are counted."""
    folders = project_directories(config_dir, project_root)
    if session is not None:
        everywhere = [*folders, *sorted((config_dir / "projects").glob("*/"))]
        held = [folder / session for folder in everywhere if (folder / f"{session}.jsonl").is_file() or (folder / session).is_dir()]
        return held[0] if held else None
    transcripts = [path for folder in folders for path in folder.glob("*.jsonl")]
    if not transcripts:
        return None
    latest = max(transcripts, key=lambda path: path.stat().st_mtime)
    return latest.with_suffix("")


def timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _count(source: dict[str, Any], key: str) -> int:
    return int(str(source.get(key, 0) or 0))


def usage_of(raw: dict[str, Any]) -> Usage:
    """A usage record's tokens; cache writes split by lifetime where the record splits them."""
    split = raw.get("cache_creation")
    if isinstance(split, dict):
        one_hour, five_minute = _count(split, "ephemeral_1h_input_tokens"), _count(split, "ephemeral_5m_input_tokens")
    else:
        one_hour, five_minute = 0, _count(raw, "cache_creation_input_tokens")
    return Usage(
        input_tokens=_count(raw, "input_tokens"),
        cache_write_5m_tokens=five_minute,
        cache_write_1h_tokens=one_hour,
        cache_read_tokens=_count(raw, "cache_read_input_tokens"),
        output_tokens=_count(raw, "output_tokens"),
    )


def run_from_usages(agent: str, description: str, model: str, usages: list[Usage], started: datetime, finished: datetime) -> AgentRun:
    return AgentRun(
        agent=agent,
        description=description,
        model=model,
        requests=len(usages),
        input_tokens=sum(usage.input_tokens for usage in usages),
        cache_write_5m_tokens=sum(usage.cache_write_5m_tokens for usage in usages),
        cache_write_1h_tokens=sum(usage.cache_write_1h_tokens for usage in usages),
        cache_read_tokens=sum(usage.cache_read_tokens for usage in usages),
        output_tokens=sum(usage.output_tokens for usage in usages),
        started=started,
        finished=finished,
        first_request_tokens=usages[0].context_tokens if usages else 0,
    )


def _tool_uses(message: dict[str, Any]) -> Iterable[dict[str, Any]]:
    content = message.get("content")
    return [block for block in content if isinstance(block, dict) and block.get("type") == "tool_use"] if isinstance(content, list) else []


def is_help_call(tool_use: dict[str, Any]) -> bool:
    """A shell command asking a tool for its `--help`."""
    command = tool_use.get("input", {}).get("command") if isinstance(tool_use.get("input"), dict) else None
    return tool_use.get("name") == "Bash" and isinstance(command, str) and bool(HELP_FLAG.search(command))


def parse_transcript(meta: dict[str, Any], lines: list[str]) -> AgentRun | None:
    """One subagent's run, each request and each tool call counted once; None when the transcript holds no usage."""
    usage_by_request: dict[str, Usage] = {}  # in the order each request first appears
    tool_calls: dict[str, dict[str, Any]] = {}
    model = ""
    times: list[datetime] = []
    for line in lines:
        entry = json.loads(line)
        if "timestamp" in entry:
            times.append(timestamp(str(entry["timestamp"])))
        message = entry.get("message")
        if entry.get("type") != "assistant" or not isinstance(message, dict):
            continue
        for tool_use in _tool_uses(message):
            tool_calls.setdefault(str(tool_use.get("id") or len(tool_calls)), tool_use)
        if not isinstance(message.get("usage"), dict):
            continue
        key = str(entry.get("requestId") or message.get("id") or len(usage_by_request))
        usage_by_request[key] = usage_of(message["usage"])
        model = str(message.get("model", model))
    if not usage_by_request or not times:
        return None
    run = run_from_usages(
        str(meta.get("agentType", "")), str(meta.get("description", "")), model, list(usage_by_request.values()), min(times), max(times)
    )
    effort = meta.get("effort")
    return replace(
        run,
        guardrail=guardrail_of(meta),
        effort=str(effort) if isinstance(effort, str) and effort else None,
        tool_calls=len(tool_calls),
        help_calls=sum(1 for tool_use in tool_calls.values() if is_help_call(tool_use)),
        activity=tuple(sorted(times)),
    )


def with_reading(run: AgentRun, lines: list[str], reviewed_root: str, changed_paths: frozenset[str]) -> AgentRun:
    """The run with what it read, split by kind (the reading-scope measurement), and what each turn was spent on."""
    return replace(
        run,
        reading=reading_split(lines, reviewed_root, changed_paths),
        turns=tuple(classify_turns(lines, reviewed_root, changed_paths)),
    )


def mentions_root(transcript_text: str, root: str) -> bool:
    """Whether a transcript names the repository's root as a path, so its agent worked on this repository."""
    return re.search(re.escape(root) + r"(?=[/\"])", transcript_text) is not None


def agent_runs(
    session_dir: Path,
    since: datetime | None,
    guards_only: bool,
    root: str | None = None,
    before: datetime | None = None,
    changed_paths: frozenset[str] | None = None,
    guardrail_from: Callable[[dict[str, Any]], str | None] | None = None,
) -> list[AgentRun]:
    """The session's agents started in the window; with `guards_only`, only reviewers; with `root`, only those whose transcript
    names it. Given the change's paths too, each run carries what it read (the reading-scope measurement). `guardrail_from(meta)`
    replaces the tag match for backfilling runs launched before the tag existed."""
    runs: list[AgentRun] = []
    for meta_path in sorted((session_dir / "subagents").glob("*.meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if guardrail_from is not None:
            meta = {**meta, "description": f"guard:{slug}" if (slug := guardrail_from(meta)) else ""}
        if guards_only and guardrail_of(meta) is None:
            continue
        transcript = meta_path.with_name(meta_path.name.removesuffix(".meta.json") + ".jsonl")
        if not transcript.is_file():
            continue
        text = transcript.read_text(encoding="utf-8")
        if root is not None and not mentions_root(text, root):
            continue
        lines = text.splitlines()
        run = parse_transcript(meta, lines)
        if run is not None and root is not None and changed_paths is not None:
            run = with_reading(run, lines, root, changed_paths)
        if run is not None and (since is None or run.started >= since) and (before is None or run.started < before):
            runs.append(run)
    return sorted(runs, key=lambda run: run.started)


def wall_seconds(runs: list[AgentRun]) -> float:
    return (max(run.finished for run in runs) - min(run.started for run in runs)).total_seconds() if runs else 0.0


@dataclass(frozen=True)
class RunTime:
    active_seconds: int  # the sum of the reviewers' own durations
    elapsed_seconds: int  # from the first reviewer's start to the last one's finish, gaps over the threshold left out
    paused_seconds: int  # the gaps left out
    pause_threshold_minutes: int


def run_time(runs: list[AgentRun], pause_threshold_minutes: int) -> RunTime:
    """Active, elapsed and paused time. A gap longer than the threshold in which no reviewer recorded anything is a pause."""
    threshold = timedelta(minutes=pause_threshold_minutes).total_seconds()
    moments = sorted(moment for run in runs for moment in (run.activity or (run.started, run.finished)))
    gaps = [(later - earlier).total_seconds() for earlier, later in pairwise(moments)]
    return RunTime(
        active_seconds=round(sum(run.seconds for run in runs)),
        elapsed_seconds=round(sum(gap for gap in gaps if gap <= threshold)),
        paused_seconds=round(sum(gap for gap in gaps if gap > threshold)),
        pause_threshold_minutes=pause_threshold_minutes,
    )


def time_block(time: RunTime) -> dict[str, int]:
    """The run log's `time`."""
    return {
        "active_seconds": time.active_seconds,
        "elapsed_seconds": time.elapsed_seconds,
        "paused_seconds": time.paused_seconds,
        "pause_threshold_minutes": time.pause_threshold_minutes,
    }


def token_counts(runs: list[AgentRun]) -> dict[str, int]:
    """Requests and each kind of token, summed and never merged."""
    return {name: sum(getattr(run, name) for run in runs) for name in RUN_LOG_TOKEN_COUNTS}


def reviewer_entry(run: AgentRun) -> dict[str, Any]:
    """One reviewer in the run log's `cost.reviewers`: counts, model, effort and duration only."""
    entry: dict[str, Any] = {"guardrail": run.guardrail, "agent_type": run.agent, "model": run.model}
    if run.effort:
        entry["effort"] = run.effort
    entry |= {name: getattr(run, name) for name in RUN_LOG_TOKEN_COUNTS}
    entry |= {
        "first_request_tokens": run.first_request_tokens,
        "seconds": round(run.seconds),
        "tool_calls": run.tool_calls,
        "help_calls": run.help_calls,
    }
    if run.reading is not None:
        entry["reading"] = {
            kind: {"files": tally.files, "approximate_tokens": tally.approximate_tokens} for kind, tally in run.reading.items()
        }
    if run.turns is not None:
        entry["turns_by_class"] = turns_by_class(run.turns)
    return entry


_TABLE_COLUMNS = (
    "requests",
    "input_tokens",
    "cache_write_5m_tokens",
    "cache_write_1h_tokens",
    "cache_read_tokens",
    "output_tokens",
    "first_request_tokens",
    "tool_calls",
    "help_calls",
)


def render_table(runs: list[AgentRun]) -> str:
    lines = [
        "| Guardrail | Agent type | Model | Requests | Input (uncached) | Cache write 5m | Cache write 1h | Cache read | Output "
        "| First request | Tool calls | --help calls | Seconds |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for run in runs:
        cells = " | ".join(f"{getattr(run, column):,}" for column in _TABLE_COLUMNS)
        lines.append(f"| {run.guardrail or '-'} | {run.agent} | {run.model} | {cells} | {run.seconds:.0f} |")
    totals = " | ".join(f"{sum(getattr(run, column) for run in runs):,}" for column in _TABLE_COLUMNS)
    lines.append(f"| **all {len(runs)}** | | | {totals} | {wall_seconds(runs):.0f} wall |")
    return "\n".join(lines)


NOT_MEASURED: dict[str, Any] = {"measured": False}


def run_log_cost(runs: list[AgentRun], closed_questions: dict[str, Any] | None) -> dict[str, Any]:
    """The run log's `cost` block (`guideline:review-battery` § Run Log): per reviewer and in total, each kind of token apart."""
    cost: dict[str, Any] = {"measured": True, "totals": token_counts(runs), "reviewers": [reviewer_entry(run) for run in runs]}
    if closed_questions is not None:
        cost["closed_questions"] = {
            "requests": int(closed_questions.get("requests", 0)),
            "input_tokens": int(closed_questions.get("input_tokens", 0)),
            "cost_usd": str(closed_questions.get("cost_usd", "0")),
            "seconds": float(closed_questions.get("seconds", 0)),
        }
    return cost
