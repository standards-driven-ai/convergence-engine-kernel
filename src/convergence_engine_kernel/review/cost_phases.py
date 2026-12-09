"""A session's tokens split into three phases: the first pass at the work, the guardrails, and the rework the guardrails led to.

The main session's own requests are read from its transcript (`{project}/{session}.jsonl`, usage only, never content)
and placed by their time; a review agent's run (`guard-*`) is always a check, wherever it falls; any other agent goes
by its start. The markers default from the review agents themselves: guardrails begin when the first review agent starts,
and rework begins when the last agent of that first wave finishes (the wave is every review agent started before any
of them finished). A session that ran no review agent needs the markers given. Pure apart from `main_session_requests`.
"""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.review.costs import GUARD_PREFIX, AgentRun, Usage, timestamp, usage_of

PHASES = ("first_pass", "guardrails", "rework")


@dataclass(frozen=True)
class TimedRequest:
    at: datetime
    usage: Usage

    @property
    def fresh_tokens(self) -> int:
        usage = self.usage
        return usage.input_tokens + usage.cache_write_5m_tokens + usage.cache_write_1h_tokens + usage.output_tokens


@dataclass(frozen=True)
class PhaseMarkers:
    first_pass_from: datetime | None  # None: the session's first request
    guardrails_from: datetime
    rework_from: datetime
    until: datetime | None  # None: the session's last request


@dataclass
class PhaseCost:
    fresh_tokens: int = 0
    cache_read_tokens: int = 0
    requests: int = 0

    def add(self, fresh: int, cached: int, requests: int) -> None:
        self.fresh_tokens += fresh
        self.cache_read_tokens += cached
        self.requests += requests


def parse_main_transcript(lines: Iterable[str]) -> list[TimedRequest]:
    """The main session's requests, each counted once by its request ID, at the time of its first line."""
    seen: dict[str, TimedRequest] = {}
    for line in lines:
        entry: Any = json.loads(line)
        message = entry.get("message")
        if entry.get("type") != "assistant" or entry.get("isSidechain") or not isinstance(message, dict):
            continue
        if not isinstance(message.get("usage"), dict) or "timestamp" not in entry:
            continue
        key = str(entry.get("requestId") or message.get("id") or len(seen))
        if key not in seen:
            seen[key] = TimedRequest(timestamp(str(entry["timestamp"])), usage_of(message["usage"]))
        else:
            seen[key] = TimedRequest(seen[key].at, usage_of(message["usage"]))
    return sorted(seen.values(), key=lambda request: request.at)


def main_session_requests(session_transcript: Path) -> list[TimedRequest]:
    if not session_transcript.is_file():
        raise InvalidArgument(f"no session transcript at {session_transcript}")
    return parse_main_transcript(session_transcript.read_text(encoding="utf-8").splitlines())


def default_markers(agent_runs: list[AgentRun], first_pass_from: datetime | None, until: datetime | None) -> PhaseMarkers:
    reviews = [run for run in agent_runs if run.agent.startswith(GUARD_PREFIX)]
    if not reviews:
        raise InvalidArgument("no review agent ran in this session; give --guardrails-from and --rework-from")
    first_finish = min(run.finished for run in reviews)
    wave = [run for run in reviews if run.started < first_finish] or reviews
    return PhaseMarkers(first_pass_from, min(run.started for run in reviews), max(run.finished for run in wave), until)


def _phase_at(moment: datetime, markers: PhaseMarkers) -> str | None:
    if (markers.first_pass_from and moment < markers.first_pass_from) or (markers.until and moment > markers.until):
        return None
    if moment < markers.guardrails_from:
        return "first_pass"
    return "guardrails" if moment < markers.rework_from else "rework"


def phase_costs(requests: list[TimedRequest], agent_runs: list[AgentRun], markers: PhaseMarkers) -> dict[str, PhaseCost]:
    if markers.rework_from < markers.guardrails_from:
        raise InvalidArgument("rework cannot begin before the guardrails do")
    phases = {phase: PhaseCost() for phase in PHASES}
    for request in requests:
        phase = _phase_at(request.at, markers)
        if phase is not None:
            phases[phase].add(request.fresh_tokens, request.usage.cache_read_tokens, 1)
    for run in agent_runs:
        phase = _phase_at(run.started, markers)
        if phase is None:
            continue
        phases["guardrails" if run.agent.startswith(GUARD_PREFIX) else phase].add(run.fresh_tokens, run.cache_read_tokens, run.requests)
    return phases


def phases_block(phases: dict[str, PhaseCost]) -> dict[str, dict[str, int]]:
    """The run log's `cost.phases`."""
    return {
        phase: {"fresh_tokens": cost.fresh_tokens, "cache_read_tokens": cost.cache_read_tokens, "requests": cost.requests}
        for phase, cost in phases.items()
    }
