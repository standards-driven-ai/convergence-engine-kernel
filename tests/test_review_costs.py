"""What a battery run cost and how long it took, read from the harness's transcripts: reviewers known by their guardrail,
per-reviewer counts, active, elapsed and paused time, and a run log that holds counts only."""

import json
import os
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.review import cost_trends, costs
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.cli import run_start_path
from convergence_engine_kernel.review.config import config_from_mappings
from convergence_engine_kernel.review.run_start import record_run_start
from tests.conftest import lint
from tests.test_review import OPUS, base_config, begin_change, git

START = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
USAGE = {"input_tokens": 2, "cache_creation_input_tokens": 300, "cache_read_input_tokens": 5000, "output_tokens": 40}


def at(minutes: float) -> str:
    return (START + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")


def assistant(minutes: float, request: str, tools: list[dict[str, Any]] | None = None, usage: dict[str, Any] | None = None) -> str:
    message = {"id": f"m-{request}", "model": OPUS, "usage": usage or USAGE, "content": tools or []}
    return json.dumps({"type": "assistant", "timestamp": at(minutes), "requestId": request, "message": message})


def bash(call_id: str, command: str) -> dict[str, Any]:
    return {"type": "tool_use", "id": call_id, "name": "Bash", "input": {"command": command}}


class TestGuardrailOf:
    @pytest.mark.parametrize(
        "meta, guardrail",
        [
            ({"agentType": "general-purpose", "description": "guard:standards-conformance review"}, "standards-conformance"),
            ({"agentType": "general-purpose", "description": "re-run guard:explain-back reader a"}, "explain-back"),
            ({"agentType": "guard-token-efficiency", "description": "anything"}, "token-efficiency"),
            ({"agentType": "guard-explain-back-reader-b"}, "explain-back"),
            ({"agentType": "general-purpose", "description": "guard standards-conformance"}, None),
            ({"agentType": "general-purpose", "description": "xguard:standards-conformance"}, None),
            ({"agentType": "general-purpose", "description": "guard:Not-A-Slug"}, None),
            ({"agentType": "Explore"}, None),
            ({"agentType": "guard-"}, None),
        ],
    )
    def test_a_reviewer_is_known_by_its_tag_or_its_generated_type(self, meta: dict[str, Any], guardrail: str | None) -> None:
        assert costs.guardrail_of(meta) == guardrail


class TestTranscript:
    def test_tool_calls_help_calls_first_request_and_effort_are_counted(self) -> None:
        help_call, read = bash("t1", "uv run --frozen engine-review scope --help"), bash("t2", "cat x --helpful")
        lines = [
            json.dumps({"type": "user", "timestamp": at(0)}),
            assistant(1, "r1", [help_call]),
            assistant(1.5, "r1", [help_call]),  # one request written over two lines, with its tool call
            assistant(3, "r2", [read], {"input_tokens": 1, "cache_read_input_tokens": 9000, "output_tokens": 5}),
        ]
        run = costs.parse_transcript({"agentType": "general-purpose", "description": "guard:x", "effort": "medium"}, lines)
        assert run is not None
        assert (run.guardrail, run.effort, run.requests, run.tool_calls, run.help_calls) == ("x", "medium", 2, 2, 1)
        assert run.first_request_tokens == 2 + 300 + 5000
        assert run.activity == tuple(START + timedelta(minutes=m) for m in (0, 1, 1.5, 3))

    def test_a_harness_without_effort_records_none(self) -> None:
        run = costs.parse_transcript({"agentType": "guard-x"}, [assistant(0, "r1")])
        assert run is not None and run.effort is None and run.tool_calls == 0


class TestRunTime:
    def run(self, *minutes: float) -> costs.AgentRun:
        moments = tuple(START + timedelta(minutes=m) for m in minutes)
        return costs.AgentRun("a", "", OPUS, 1, 0, 0, 0, 1, 0, moments[0], moments[-1], guardrail="g", activity=moments)

    def test_gaps_over_the_threshold_are_paused_and_the_rest_elapsed(self) -> None:
        runs = [self.run(0, 5), self.run(2, 8), self.run(70, 75)]
        time = costs.run_time(runs, 10)
        assert (time.active_seconds, time.elapsed_seconds, time.paused_seconds) == (5 * 60 + 6 * 60 + 5 * 60, 13 * 60, 62 * 60)
        assert costs.run_time(runs, 120).paused_seconds == 0  # the threshold decides what a pause is
        assert costs.time_block(time)["pause_threshold_minutes"] == 10

    def test_no_reviewer_is_no_time(self) -> None:
        assert costs.run_time([], 10) == costs.RunTime(0, 0, 0, 10)


class TestFindingTheSession:
    def test_a_session_started_above_the_repository_is_found(self, tmp_path: Path) -> None:
        config, repository = tmp_path / "config", tmp_path / "work" / "repo"
        repository.mkdir(parents=True)
        above = costs.project_directory(config, tmp_path / "work")
        above.mkdir(parents=True)
        (above / "older.jsonl").write_text("")
        (above / "newer.jsonl").write_text("")
        os.utime(above / "older.jsonl", (1, 1))
        assert costs.session_directory(config, repository, None) == above / "newer"
        assert costs.session_directory(config, repository, "older") == above / "older"
        assert costs.session_directory(config, repository, "missing") is None
        assert costs.session_directory(tmp_path / "empty", repository, None) is None

    def test_a_session_named_is_found_in_any_project_folder_but_never_taken_as_the_latest(self, tmp_path: Path) -> None:
        config, repository = tmp_path / "config", tmp_path / "work" / "repo"
        repository.mkdir(parents=True)
        elsewhere = costs.project_directory(config, tmp_path / "unrelated")
        elsewhere.mkdir(parents=True)
        (elsewhere / "away.jsonl").write_text("")
        assert costs.session_directory(config, repository, "away") == elsewhere / "away"
        assert costs.session_directory(config, repository, None) is None

    def test_a_transcript_names_the_root_only_as_a_whole_folder(self) -> None:
        assert costs.mentions_root('"cwd":"/w/repo"', "/w/repo")
        assert costs.mentions_root("cat /w/repo/README.md", "/w/repo")
        assert not costs.mentions_root("cat /w/repo-other/README.md", "/w/repo")


class TestAgentRuns:
    def write(self, session: Path, name: str, meta: dict[str, Any], lines: list[str]) -> None:
        (session / "subagents").mkdir(parents=True, exist_ok=True)
        (session / "subagents" / f"{name}.meta.json").write_text(json.dumps(meta))
        (session / "subagents" / f"{name}.jsonl").write_text("\n".join(lines) + "\n")

    def test_reviewers_of_this_repository_in_the_window_whatever_their_agent_type(self, tmp_path: Path) -> None:
        here, there = "/w/repo", "/w/other"
        self.write(
            tmp_path, "a", {"agentType": "general-purpose", "description": "guard:one"}, [assistant(1, "r", [bash("t", f"cat {here}/x")])]
        )
        self.write(
            tmp_path, "b", {"agentType": "general-purpose", "description": "guard:two"}, [assistant(2, "r", [bash("t", f"cat {there}/x")])]
        )
        self.write(
            tmp_path, "c", {"agentType": "general-purpose", "description": "helper"}, [assistant(3, "r", [bash("t", f"cat {here}/x")])]
        )
        self.write(tmp_path, "d", {"agentType": "guard-three"}, [assistant(90, "r", [bash("t", f"cat {here}/x")])])
        assert [run.guardrail for run in costs.agent_runs(tmp_path, None, guards_only=True, root=here)] == ["one", "three"]
        before = START + timedelta(minutes=60)
        assert [run.guardrail for run in costs.agent_runs(tmp_path, None, True, root=here, before=before)] == ["one"]
        assert len(costs.agent_runs(tmp_path, None, guards_only=False)) == 4
        legacy = costs.agent_runs(
            tmp_path, None, True, root=here, guardrail_from=lambda meta: "old" if meta.get("description") == "helper" else None
        )
        assert [run.guardrail for run in legacy] == ["old", "three"]  # a generated reviewer's type still names its guardrail


class TestPauseThresholdSetting:
    def test_it_defaults_to_ten_minutes_and_takes_the_repositorys_own(self) -> None:
        assert config_from_mappings(base_config(), ()).pause_threshold_minutes == 10
        assert config_from_mappings(base_config(run_log={"pause_threshold_minutes": 25}), ()).pause_threshold_minutes == 25

    @pytest.mark.parametrize(
        "run_log, message",
        [({"pause_threshold_minutes": 0}, "at least 1"), ({"gap": 5}, "holds only pause_threshold_minutes"), (3, "mapping")],
    )
    def test_a_bad_setting_is_refused(self, run_log: Any, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            config_from_mappings(base_config(run_log=run_log), ())


SESSION_ID = "5e551011-0000-4000-8000-00000000abcd"
TASK_DESCRIPTION = "guard:standards-conformance a confidential task description"


@pytest.fixture
def measured_engine(engine_repository: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An engine whose group opted in to measuring, with one session's transcripts on the machine."""
    config = base_config(
        surfaces={"records": ["decisions/**"]}, guardrails={"standards-conformance": ["all"]}, agent_models={"default": OPUS}
    )
    (engine_repository / ".engine-review.yaml").write_text(yaml.safe_dump(config))
    (engine_repository / "group-configuration.yaml").write_text("advanced:\n  measurement:\n    battery_costs: true\n")
    (engine_repository / "workspace.yaml").write_text(
        "workspace_uuid: 00000000-0000-4000-8000-000000000077\nworkspace_slug: group\nworkspace_name: Group\n"
    )
    git(engine_repository, "init", "-q", "-b", "main")
    git(engine_repository, "add", "-A")
    git(engine_repository, "commit", "-q", "-m", "start")
    begin_change(engine_repository)
    (engine_repository / "README.md").write_text("changed\n")
    harness = tmp_path / "harness"
    session = costs.project_directory(harness, engine_repository) / SESSION_ID
    (session.parent / f"{SESSION_ID}.jsonl").parent.mkdir(parents=True)
    (session.parent / f"{SESSION_ID}.jsonl").write_text("")
    reading = bash("t1", f"cat {engine_repository}/README.md")
    line = json.loads(assistant(0, "r1", [reading]))
    line |= {"sessionId": SESSION_ID, "cwd": str(engine_repository), "gitBranch": "change"}
    answer = {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "changed\n"}]}}
    TestAgentRuns().write(
        session,
        "a",
        {"agentType": "general-purpose", "description": TASK_DESCRIPTION, "effort": "high"},
        [json.dumps(line), json.dumps(answer)],
    )
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(harness))
    record_run_start(run_start_path(engine_repository), START)  # as `start-run` does, before the reviewers start
    return engine_repository


class TestMeasuredRunLog:
    def test_new_run_log_fills_the_cost_and_time_from_the_transcripts(
        self, measured_engine: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert (
            review_main(["--root", str(measured_engine), "new-run-log", "--findings", "standards-conformance=", "--session", SESSION_ID])
            == 0
        )
        log = yaml.safe_load((measured_engine / capsys.readouterr().out.strip()).read_text())
        (reviewer,) = log["cost"]["reviewers"]
        assert (reviewer["guardrail"], reviewer["agent_type"], reviewer["effort"], reviewer["tool_calls"]) == (
            "standards-conformance",
            "general-purpose",
            "high",
            1,
        )
        assert log["cost"]["totals"]["cache_read_tokens"] == 5000 and log["time"]["pause_threshold_minutes"] == 10
        assert lint(measured_engine) == []

    def test_each_reviewer_says_what_it_read(self, measured_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert (
            review_main(["--root", str(measured_engine), "new-run-log", "--findings", "standards-conformance=", "--session", SESSION_ID])
            == 0
        )
        log = yaml.safe_load((measured_engine / capsys.readouterr().out.strip()).read_text())
        assert log["cost"]["reviewers"][0]["reading"]["change"]["files"] == 1  # README.md, the change
        assert log["cost"]["reviewers"][0]["turns_by_class"] == {"read-change": {"turns": 1, "in_a_row": 0}}
        assert re.fullmatch(r"[0-9a-f]{40}", log["kernel_commit"])
        assert lint(measured_engine) == []
        assert review_main(["--root", str(measured_engine), "report-costs", "--session", SESSION_ID]) == 0
        assert "reading:" in capsys.readouterr().out

    def test_a_run_log_holds_no_session_path_or_task_description(self, measured_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert (
            review_main(["--root", str(measured_engine), "new-run-log", "--findings", "standards-conformance=", "--session", SESSION_ID])
            == 0
        )
        text = (measured_engine / capsys.readouterr().out.strip()).read_text()
        for private in (
            SESSION_ID,
            str(measured_engine),
            str(measured_engine.parent),
            "confidential",
            "harness",
            ".jsonl",
            os.sep + "Users",
        ):
            assert private not in text, private

    def test_only_reviewers_started_since_the_run_began_are_counted(
        self, measured_engine: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        run_start_path(measured_engine).unlink()
        record_run_start(run_start_path(measured_engine), START + timedelta(minutes=1))  # after the one reviewer started
        arguments = ["--root", str(measured_engine), "new-run-log", "--findings", "standards-conformance=", "--session", SESSION_ID]
        assert review_main(arguments) == 2
        assert "no cache reads, so its reviewers were not found" in capsys.readouterr().err
        assert review_main([*arguments, "--since", at(0)]) == 0

    def test_reviewers_launched_untagged_are_refused_rather_than_logged_as_free(
        self, measured_engine: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        meta = next((costs.config_directory() / "projects").glob(f"*/{SESSION_ID}/subagents/a.meta.json"))
        meta.write_text(json.dumps({"agentType": "general-purpose", "description": "standards-conformance review"}))
        assert (
            review_main(["--root", str(measured_engine), "new-run-log", "--findings", "standards-conformance=", "--session", SESSION_ID])
            == 2
        )
        assert "no cache reads, so its reviewers were not found" in capsys.readouterr().err
        assert not (measured_engine / "guard-log").exists()


def measured_record(lines_added: int, cache_read: int, first: int, reference: int | None = None) -> dict[str, Any]:
    reviewer: dict[str, Any] = {"first_request_tokens": first}
    if reference is not None:
        reviewer["reading"] = {"reference": {"files": 3, "approximate_tokens": reference}}
    totals = dict.fromkeys(("requests", "input_tokens", "cache_write_5m_tokens", "cache_write_1h_tokens", "output_tokens"), 1)
    return {
        "change_size": {"files_changed": 1, "lines_added": lines_added, "lines_removed": 0},
        "cost": {"measured": True, "totals": {**totals, "cache_read_tokens": cache_read}, "reviewers": [reviewer]},
    }


class TestCostAgainstSize:
    def test_only_a_measured_version_two_cost_counts(self) -> None:
        assert cost_trends.run_cost("a.yaml", {"cost": {"agent_runs": 1}}, "kernel") is None
        assert cost_trends.run_cost("a.yaml", {"cost": {"measured": False}}, "kernel") is None
        run = cost_trends.run_cost("a.yaml", measured_record(5, 900, 30), "kernel")
        assert run is not None and (run.lines_changed, run.totals["cache_read_tokens"], run.first_request_tokens) == (5, 900, (30,))
        assert run.reference_tokens is None
        unsized = cost_trends.run_cost("b.yaml", {"cost": measured_record(5, 900, 30, reference=70)["cost"]}, "kernel")
        assert unsized is not None and (unsized.lines_changed, unsized.reference_tokens) == (None, 70)

    def test_the_summary_gives_the_fixed_cost_and_how_cache_reads_follow_size_and_reference(self) -> None:
        runs = [
            cost_trends.run_cost(f"{n}.yaml", measured_record(lines, reads, first, reference), "kernel")
            for n, (lines, reads, first, reference) in enumerate([(3, 100, 10, 900), (70, 300, 20, 100), (200, 200, 30, 500)])
        ]
        text = cost_trends.render_cost_against_size([run for run in runs if run is not None])
        assert "kernel: 3 measured run(s); median first request 20 tokens" in text
        assert "against lines changed: 0.50 over 3 runs" in text and "against reference read: -1.00 over 3 runs" in text
        assert text.index("| 0.yaml |") < text.index("| 2.yaml |")

    def test_backfills_are_read_beside_the_logs_with_their_size_unknown(self, tmp_path: Path) -> None:
        (tmp_path / "guard-log" / "backfills").mkdir(parents=True)
        (tmp_path / "guard-log" / "a.yaml").write_text(yaml.safe_dump(measured_record(5, 900, 30)))
        (tmp_path / "guard-log" / "backfills" / "b.yaml").write_text(yaml.safe_dump({"cost": measured_record(5, 400, 30)["cost"]}))
        (tmp_path / "guard-log" / "c.yaml").write_text("cost: [unclosed")
        runs = cost_trends.read_run_costs([tmp_path])
        assert [(run.name, run.lines_changed) for run in runs] == [("a.yaml", 5), ("backfills/b.yaml", None)]

    def test_too_few_or_unvarying_runs_give_no_correlation(self) -> None:
        one = cost_trends.run_cost("a.yaml", measured_record(5, 900, 30), "kernel")
        assert one is not None
        assert "too few runs (1)" in cost_trends.render_cost_against_size([one])
        same = [cost_trends.run_cost(f"{n}.yaml", measured_record(5, 900, 30), "x") for n in range(3)]
        assert "undefined over 3 runs" in cost_trends.render_cost_against_size([run for run in same if run is not None])
