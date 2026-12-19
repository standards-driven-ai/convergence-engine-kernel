"""A session's tokens by phase, and what guardrails and rework add to the first pass across runs."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.review import cost_phases, cost_trends
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.cost_phases import PhaseMarkers, TimedRequest, default_markers, parse_main_transcript, phase_costs
from convergence_engine_kernel.review.cost_trends import RunPhases, headline, render_svg, render_text, run_phases, trends
from convergence_engine_kernel.review.costs import AgentRun, Usage, project_directory
from tests.test_review_session_agents import opted_in, reviewed_change

START = datetime(2026, 12, 7, 10, 0, tzinfo=UTC)


def at(minutes: int) -> datetime:
    return START + timedelta(minutes=minutes)


def request(minutes: int, fresh: int, cached: int = 0) -> TimedRequest:
    return TimedRequest(at(minutes), Usage(input_tokens=fresh, cache_read_tokens=cached))


def agent(name: str, started: int, finished: int, fresh: int = 100, cached: int = 1000) -> AgentRun:
    return AgentRun(name, "", "m", 2, fresh, 0, 0, cached, 0, at(started), at(finished))


def transcript_line(minutes: int, request_id: str, output: int, sidechain: bool = False) -> str:
    usage = {"input_tokens": 10, "cache_read_input_tokens": 50, "output_tokens": output}
    return json.dumps(
        {
            "type": "assistant",
            "timestamp": at(minutes).isoformat(),
            "requestId": request_id,
            "isSidechain": sidechain,
            "message": {"usage": usage},
        }
    )


class TestTranscript:
    def test_each_request_counts_once_at_its_first_line_and_sidechains_are_skipped(self) -> None:
        lines = [transcript_line(1, "r1", 5), transcript_line(2, "r1", 7), transcript_line(3, "r2", 1, sidechain=True), '{"type": "user"}']
        parsed = parse_main_transcript(lines)
        assert [(item.at, item.usage.output_tokens, item.fresh_tokens) for item in parsed] == [(at(1), 7, 17)]


class TestMarkers:
    def test_guardrails_start_with_the_first_review_agent_and_rework_after_its_wave(self) -> None:
        runs = [agent("guard-a", 30, 40), agent("guard-b", 31, 45), agent("guard-a", 60, 65), agent("Explore", 5, 8)]
        markers = default_markers(runs, None, None)
        assert (markers.guardrails_from, markers.rework_from) == (at(30), at(45))

    def test_without_a_review_agent_the_markers_must_be_given(self) -> None:
        with pytest.raises(InvalidArgument, match="guardrails-from"):
            default_markers([agent("Explore", 1, 2)], None, None)


class TestPhaseCosts:
    def test_requests_go_by_time_review_agents_are_always_guardrails_and_others_by_start(self) -> None:
        markers = PhaseMarkers(at(0), at(30), at(45), at(90))
        requests = [request(-5, 999), request(10, 100, 1), request(35, 20, 2), request(50, 40, 4), request(95, 999)]
        runs = [
            agent("guard-a", 31, 44, 300, 3),
            agent("guard-a", 60, 65, 50, 5),
            agent("Explore", 5, 8, 7, 7),
            agent("Plan", 70, 71, 9, 9),
        ]
        phases = cost_phases.phases_block(phase_costs(requests, runs, markers))
        assert phases == {
            "first_pass": {"fresh_tokens": 107, "cache_read_tokens": 8, "requests": 3},
            "guardrails": {"fresh_tokens": 370, "cache_read_tokens": 10, "requests": 5},
            "rework": {"fresh_tokens": 49, "cache_read_tokens": 13, "requests": 3},
        }

    def test_rework_cannot_precede_the_guardrails(self) -> None:
        with pytest.raises(InvalidArgument):
            phase_costs([], [], PhaseMarkers(None, at(30), at(10), None))


def phased(domain: str, first: int, guardrails: int, rework: int, cached_first: int = 0) -> RunPhases:
    def counts(fresh: int, cached: int) -> dict[str, int]:
        return {"fresh_tokens": fresh, "cache_read_tokens": cached, "requests": 1}

    return RunPhases(
        "p",
        domain,
        {"first_pass": counts(first, cached_first), "guardrails": counts(guardrails, guardrails * 2), "rework": counts(rework, rework)},
    )


class TestTrends:
    def test_each_domain_gets_median_range_and_count_and_unsplit_runs_are_counted_apart(self) -> None:
        runs = [
            phased("kernel", 100, 40, 10, 100),
            phased("kernel", 100, 60, 30, 100),
            phased("kernel", 100, 90, 20, 0),
            phased("writing", 200, 100, 0),
            RunPhases("q", "kernel", None),
            phased("kernel", 0, 5, 5),
        ]
        kernel, writing = trends(runs)
        assert (
            kernel.fresh["guardrails"].median,
            kernel.fresh["guardrails"].low,
            kernel.fresh["guardrails"].high,
            kernel.fresh["guardrails"].runs,
        ) == (
            0.6,
            0.4,
            0.9,
            3,
        )
        assert kernel.fresh["rework"].median == 0.2
        assert kernel.cached["guardrails"].runs == 2
        assert kernel.unsplit_runs == 2
        assert writing.fresh["guardrails"].median == 0.5
        assert (
            headline([kernel])[0] == "kernel: guardrails add 60% fresh tokens to the first pass (range 40% to 90%), "
            "and rework adds 20% (10% to 30%), over 3 run(s)."
        )
        assert "| kernel | fresh | 60% (40% to 90%) | 20% (10% to 30%) | 3 | 2 |" in render_text([kernel])

    def test_a_domain_without_phases_says_so(self) -> None:
        only = trends([RunPhases("q", "kernel", None)])
        assert headline(only) == ["kernel: no run with phases yet (1 without)."]
        assert "| kernel | fresh | none | none | 0 | 1 |" in render_text(only)

    def test_the_domain_comes_from_the_log_then_the_repository(self) -> None:
        assert run_phases("p", {"cost": {"domain": "writing"}}, "kernel").domain == "writing"
        assert run_phases("p", {"cost": {"agent_runs": 1}}, "kernel") == RunPhases("p", "kernel", None)
        assert run_phases("p", {"lint": {}}, "kernel").phases is None

    def test_the_graph_has_a_mark_and_a_tooltip_per_increase(self) -> None:
        svg = render_svg(trends([phased("kernel", 100, 40, 10), phased("writing", 100, 80, 20)]))
        assert svg.count("<title>") == 4
        assert "kernel, guardrails: median 40%, range 40% to 40%, 1 run(s)" in svg
        assert "prefers-color-scheme: dark" in svg


class TestCommands:
    def test_cost_trends_reads_each_repositorys_run_logs_and_writes_the_graph(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        engine = tmp_path / "engine"
        (engine / "guard-log").mkdir(parents=True)
        (engine / "engine.yaml").write_text("engine_slug: writing\n")
        phases = {phase: {"fresh_tokens": 100, "cache_read_tokens": 10, "requests": 1} for phase in ("first_pass", "guardrails", "rework")}
        (engine / "guard-log" / "a.yaml").write_text(yaml.safe_dump({"run_log_uuid": "x", "cost": {"phases": phases}}))
        (engine / "guard-log" / "b.yaml").write_text("run_log_uuid: y\n")
        graph = tmp_path / "trends.svg"
        assert review_main(["--root", str(tmp_path), "cost-trends", str(engine), "--graph", str(graph)]) == 0
        assert "writing: guardrails add 100% fresh tokens" in capsys.readouterr().out
        assert graph.read_text().startswith("<svg")
        assert cost_trends.repository_domain(tmp_path) == "kernel"

    def test_report_costs_adds_phases_from_the_session_transcript(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        config = tmp_path / "config"
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(config))
        root = tmp_path / "repo"
        root.mkdir()
        opted_in(root)
        reviewed_change(root)
        project = project_directory(config, root)
        session = project / "s1"
        (session / "subagents").mkdir(parents=True)
        (project / "s1.jsonl").write_text(
            "\n".join([transcript_line(1, "a", 90), transcript_line(40, "b", 30), transcript_line(80, "c", 50)])
        )
        (session / "subagents" / "x.meta.json").write_text(json.dumps({"agentType": "guard-a"}))
        (session / "subagents" / "x.jsonl").write_text("\n".join([transcript_line(30, "g1", 5), transcript_line(60, "g2", 5)]))
        assert review_main(["--root", str(root), "report-costs", "--session", "s1", "--phases"]) == 0
        cost = yaml.safe_load(capsys.readouterr().out.split("\n\n", 1)[1])["cost"]
        assert cost["domain"] == "kernel"
        assert cost["phases"]["first_pass"] == {"fresh_tokens": 100, "cache_read_tokens": 50, "requests": 1}
        assert cost["phases"]["guardrails"]["requests"] == 3  # the main session at minute 40 and the agent's two
        assert cost["phases"]["rework"]["requests"] == 1
        assert (
            review_main(["--root", str(root), "report-costs", "--session", "s1", "--phases", "--guardrails-from", at(0).isoformat()]) == 0
        )
