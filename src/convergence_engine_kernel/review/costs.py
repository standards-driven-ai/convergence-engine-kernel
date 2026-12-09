"""What a battery run cost, read from the agent harness's own transcripts rather than tallied by an agent.

Claude Code keeps each session's subagents under `{config dir}/projects/{project}/{session}/subagents/`: a
`.meta.json` naming the agent type and a `.jsonl` transcript whose assistant messages carry usage. One API request
is written as several transcript lines repeating the same usage, so each request is counted once, by its
`requestId` (or, without one, its message ID). That is the harness's own layout as the first engine built observed
it (2026-10-25), not a documented interface: if a report comes back empty after a harness update, check the layout
first.

Fresh tokens are uncached input, cache writes (5-minute and 1-hour lifetimes, kept apart as the usage records them)
and output; cached tokens are cache reads. A usage without the lifetime split counts its cache writes as 5-minute.
Measuring is an advanced opt-in (`decision:2026-11-26-measurement-is-an-advanced-opt-in`): nothing runs
this unless asked.
"""

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

CONFIG_DIRECTORY_VARIABLE = "CLAUDE_CONFIG_DIR"
GUARD_PREFIX = "guard-"


@dataclass(frozen=True)
class Usage:
    """One API request's tokens, by kind."""

    input_tokens: int = 0
    cache_write_5m_tokens: int = 0
    cache_write_1h_tokens: int = 0
    cache_read_tokens: int = 0
    output_tokens: int = 0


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


def config_directory() -> Path:
    value = os.environ.get(CONFIG_DIRECTORY_VARIABLE)
    return Path(value).expanduser() if value else Path.home() / ".claude"


def project_directory(config_dir: Path, project_root: Path) -> Path:
    return config_dir / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project_root.resolve()))


def latest_session(project_dir: Path) -> str | None:
    sessions = sorted(project_dir.glob("*.jsonl"), key=lambda path: path.stat().st_mtime, reverse=True)
    return sessions[0].stem if sessions else None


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
    )


def parse_transcript(meta: dict[str, Any], lines: list[str]) -> AgentRun | None:
    """One subagent's run, each request counted once; None when the transcript holds no usage."""
    usage_by_request: dict[str, Usage] = {}
    model = ""
    times: list[datetime] = []
    for line in lines:
        entry = json.loads(line)
        if "timestamp" in entry:
            times.append(timestamp(str(entry["timestamp"])))
        message = entry.get("message")
        if entry.get("type") != "assistant" or not isinstance(message, dict) or not isinstance(message.get("usage"), dict):
            continue
        key = str(entry.get("requestId") or message.get("id") or len(usage_by_request))
        usage_by_request[key] = usage_of(message["usage"])
        model = str(message.get("model", model))
    if not usage_by_request or not times:
        return None
    return run_from_usages(
        str(meta.get("agentType", "")), str(meta.get("description", "")), model, list(usage_by_request.values()), min(times), max(times)
    )


def agent_runs(session_dir: Path, since: datetime | None, guards_only: bool) -> list[AgentRun]:
    runs: list[AgentRun] = []
    for meta_path in sorted((session_dir / "subagents").glob("*.meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if guards_only and not str(meta.get("agentType", "")).startswith(GUARD_PREFIX):
            continue
        transcript = meta_path.with_name(meta_path.name.removesuffix(".meta.json") + ".jsonl")
        if not transcript.is_file():
            continue
        run = parse_transcript(meta, transcript.read_text(encoding="utf-8").splitlines())
        if run is not None and (since is None or run.started >= since):
            runs.append(run)
    return sorted(runs, key=lambda run: run.started)


def wall_seconds(runs: list[AgentRun]) -> float:
    return (max(run.finished for run in runs) - min(run.started for run in runs)).total_seconds() if runs else 0.0


_TABLE_COLUMNS = (
    "requests",
    "input_tokens",
    "cache_write_5m_tokens",
    "cache_write_1h_tokens",
    "cache_read_tokens",
    "output_tokens",
    "fresh_tokens",
    "total_tokens",
)


def render_table(runs: list[AgentRun]) -> str:
    lines = [
        "| Agent | Model | Requests | Input (uncached) | Cache write 5m | Cache write 1h | Cache read | Output | Fresh | Total | Seconds |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for run in runs:
        cells = " | ".join(f"{getattr(run, column):,}" for column in _TABLE_COLUMNS)
        lines.append(f"| {run.agent} | {run.model} | {cells} | {run.seconds:.0f} |")
    totals = " | ".join(f"{sum(getattr(run, column) for run in runs):,}" for column in _TABLE_COLUMNS)
    lines.append(f"| **all {len(runs)}** | | {totals} | {wall_seconds(runs):.0f} wall |")
    return "\n".join(lines)


def run_log_cost(runs: list[AgentRun], closed_questions: dict[str, Any] | None) -> dict[str, Any]:
    """The run log's `cost` block (`guideline:review-battery` § Run Log)."""
    cost: dict[str, Any] = {
        "agent_runs": len(runs),
        "approximate_tokens": sum(run.total_tokens for run in runs),
        "fresh_tokens": sum(run.fresh_tokens for run in runs),
        "cache_read_tokens": sum(run.cache_read_tokens for run in runs),
        "agent_requests": sum(run.requests for run in runs),
        "wall_seconds": round(wall_seconds(runs)),
    }
    if closed_questions is not None:
        cost["closed_questions"] = {
            "requests": int(closed_questions.get("requests", 0)),
            "input_tokens": int(closed_questions.get("input_tokens", 0)),
            "cost_usd": str(closed_questions.get("cost_usd", "0")),
            "seconds": float(closed_questions.get("seconds", 0)),
        }
    return cost
