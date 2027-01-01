"""engine-review: the optional configuration keys, cost reports from transcripts, and the tasks the session's blind readers are
launched with."""

import datetime
import json
import shlex
from decimal import Decimal
from pathlib import Path
from typing import Any, ClassVar

import pytest

from convergence_engine_kernel.configuration import read_configuration
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.review import costs
from convergence_engine_kernel.review.battery import explain_back, write_reviewer_files
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.config import config_from_mappings
from convergence_engine_kernel.review.explain_back import PROMPT, reader_task
from convergence_engine_kernel.review.reviewers import AGENTS_DIRECTORY
from convergence_engine_kernel.review.session_agents import (
    AgentTask,
    launch_line,
    launch_prompt,
    opencode_headless_line,
    require_agent_definitions,
)
from tests.conftest import add_configuration, fixed_uuid, write_as_old_file, write_configuration
from tests.test_review import HAIKU, OPUS, base_config, begin_change, git, write_review_settings

MODES = frozenset({"agentic", "hybrid", "shadow"})
PERMISSION = {
    "member_uuid": fixed_uuid(70, 4),
    "capability": "permit-workspace-content",
    "ratified_on": datetime.date(2026, 11, 27),
    "stated_at": "2026-11-27T10:15:00-08:00",
}
T0 = datetime.datetime(2026, 11, 27, 12, 0, tzinfo=datetime.UTC)


class TestOptionalConfiguration:
    def test_the_optional_keys_default(self) -> None:
        config = config_from_mappings(base_config(), (), MODES)
        assert (config.default_mode, config.closed_questions) == ("agentic", None)

    def test_the_optional_keys_are_read(self) -> None:
        raw = base_config(
            default_mode="shadow",
            change_signer="none",
            closed_questions={
                "model": "judge-1",
                "input_price_per_million_tokens": "0.042",
                "confidence": {"default": 0.75, "by_guardrail": {"hidden-choice": 0.9}},
                "maximum_questions_per_request": 12,
                "reask_with_options_reversed": True,
                "workspace_content_permitted_by": PERMISSION,
            },
        )
        config = config_from_mappings(raw, (), MODES)
        assert config.default_mode == "shadow"
        closed_questions = config.closed_questions
        assert closed_questions is not None
        assert closed_questions.input_price_per_million_tokens == Decimal("0.042")
        assert (closed_questions.threshold("hidden-choice"), closed_questions.threshold("other")) == (0.9, 0.75)
        assert (closed_questions.maximum_questions_per_request, closed_questions.maximum_parallel_requests) == (12, 8)
        permitted = closed_questions.workspace_content_permitted_by
        assert permitted is not None and (permitted.member_uuid, permitted.capability) == (fixed_uuid(70, 4), "permit-workspace-content")
        assert permitted.stated_at == datetime.datetime(2026, 11, 27, 10, 15, tzinfo=datetime.timezone(datetime.timedelta(hours=-8)))
        assert permitted.ratified_on == datetime.date(2026, 11, 27)

    PRICE: ClassVar[dict[str, str]] = {"model": "judge-1", "input_price_per_million_tokens": "0.042"}

    @pytest.mark.parametrize(
        "overrides, message",
        [
            ({"default_mode": "fast"}, "default_mode"),
            ({"headless": {"command": ["claude", "-p"]}}, "headless"),
            ({"closed_questions": {"model": "judge-1"}}, "needs model and input_price"),
            ({"closed_questions": {**PRICE, "input_price_per_million_tokens": 0.042}}, "quoted"),
            ({"closed_questions": {**PRICE, "input_price_per_million_tokens": "cheap"}}, "decimal"),
            ({"closed_questions": {**PRICE, "confidence": {"default": 0.2}}}, "from 0.5 to 1"),
            ({"closed_questions": {**PRICE, "confidence": {"by_guardrail": {"x": 2}}}}, "from 0.5 to 1"),
            ({"closed_questions": {**PRICE, "maximum_parallel_requests": 0}}, "at least 1"),
            ({"closed_questions": {**PRICE, "reask_with_options_reversed": "yes"}}, "true or false"),
            (
                {"closed_questions": {**PRICE, "workspace_content_permitted_by": {"by_role": "standards-maintainer"}}},
                "holds exactly member_uuid",
            ),
            (
                {"closed_questions": {**PRICE, "workspace_content_permitted_by": {**PERMISSION, "capability": "ratify-decision"}}},
                "must be `permit-workspace-content`",
            ),
            ({"closed_questions": {**PRICE, "workspace_content_permitted_by": {**PERMISSION, "ratified_on": "soon"}}}, "must be a date"),
            (
                {"closed_questions": {**PRICE, "workspace_content_permitted_by": {**PERMISSION, "source": "https://example.invalid/pr/1"}}},
                "a stated approval records stated_at, not source",
            ),
            (
                {"closed_questions": {**PRICE, "workspace_content_permitted_by": {**PERMISSION, "quote": "Yes."}}},
                "quote is no longer recorded",
            ),
        ],
    )
    def test_each_breach_is_refused(self, overrides: dict[str, Any], message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            config_from_mappings(base_config(**overrides), (), MODES)


class TestChangeSigner:
    """`review.change_signer` is checked by the settings as they resolve it, whichever folder sets it."""

    def test_each_allowed_value_is_read(self, tmp_path: Path) -> None:
        for signer in ("none", "person"):
            write_configuration(tmp_path, "review", {"change_signer": signer}, directory="group-managed")
            assert read_configuration(tmp_path).get("review.change_signer").value == signer

    @pytest.mark.parametrize("under", ["", "notes"])
    def test_any_other_value_is_refused(self, tmp_path: Path, under: str) -> None:
        write_configuration(tmp_path, "review", {"change_signer": "robot"}, directory="group-managed", under=under)
        with pytest.raises(MalformedRecord, match="change_signer"):
            read_configuration(tmp_path).get("review.change_signer", "notes/a.md")


def transcript_line(kind: str, at: str, request: str | None = None, usage: dict[str, Any] | None = None) -> str:
    entry: dict[str, Any] = {"type": kind, "timestamp": at}
    if request is not None:
        entry["requestId"] = request
    if usage is not None:
        entry["message"] = {"id": "m", "model": OPUS, "usage": usage}
    return json.dumps(entry)


class TestCosts:
    USAGE: ClassVar[dict[str, Any]] = {
        "input_tokens": 3,
        "cache_creation_input_tokens": 50,
        "cache_creation": {"ephemeral_5m_input_tokens": 20, "ephemeral_1h_input_tokens": 30},
        "cache_read_input_tokens": 400,
        "output_tokens": 9,
    }

    def test_usage_splits_cache_writes_by_lifetime_or_counts_them_as_five_minute(self) -> None:
        assert costs.usage_of(self.USAGE) == costs.Usage(3, 20, 30, 400, 9)
        assert costs.usage_of({"cache_creation_input_tokens": 50}) == costs.Usage(0, 50, 0, 0, 0)

    def test_a_request_repeated_over_several_lines_is_counted_once(self) -> None:
        lines = [
            transcript_line("user", "2026-11-27T12:00:00Z"),
            transcript_line("assistant", "2026-11-27T12:00:05Z", "r1", self.USAGE),
            transcript_line("assistant", "2026-11-27T12:00:06Z", "r1", self.USAGE),
            transcript_line("assistant", "2026-11-27T12:00:10Z", "r2", {"input_tokens": 1, "output_tokens": 1}),
        ]
        run = costs.parse_transcript({"agentType": "guard-x", "description": "d"}, lines)
        assert run is not None
        assert (run.agent, run.model, run.requests, run.input_tokens, run.cache_read_tokens) == ("guard-x", OPUS, 2, 4, 400)
        assert (run.fresh_tokens, run.total_tokens, run.seconds) == (4 + 50 + 10, 4 + 50 + 10 + 400, 10.0)

    def test_a_transcript_without_usage_is_no_run(self) -> None:
        assert costs.parse_transcript({}, [transcript_line("user", "2026-11-27T12:00:00Z")]) is None

    def test_agent_runs_keep_only_guards_started_since(self, tmp_path: Path) -> None:
        subagents = tmp_path / "subagents"
        subagents.mkdir()
        for name, agent, at in (
            ("a", "guard-one", "12:00"),
            ("b", "Explore", "12:01"),
            ("c", "guard-two", "11:00"),
            ("d", "guard-three", "12:02"),
        ):
            (subagents / f"{name}.meta.json").write_text(json.dumps({"agentType": agent}))
            if name != "d":  # a meta file without its transcript is skipped
                (subagents / f"{name}.jsonl").write_text(transcript_line("assistant", f"2026-11-27T{at}:00Z", "r", self.USAGE) + "\n")
        since = datetime.datetime(2026, 11, 27, 11, 30, tzinfo=datetime.UTC)
        assert [run.agent for run in costs.agent_runs(tmp_path, since, guards_only=True)] == ["guard-one"]
        assert [run.agent for run in costs.agent_runs(tmp_path, None, guards_only=False)] == ["guard-two", "guard-one", "Explore"]

    def test_the_cost_block_and_the_table_total_every_run(self) -> None:
        one = costs.run_from_usages("guard-a", "", OPUS, [costs.Usage(1, 2, 3, 4, 5)], T0, T0 + datetime.timedelta(seconds=30))
        two = costs.run_from_usages("guard-b", "", HAIKU, [costs.Usage(10, 0, 0, 0, 10)], T0, T0 + datetime.timedelta(seconds=60))
        block = costs.run_log_cost([one, two], {"requests": 3, "input_tokens": 900, "cost_usd": "0.01", "seconds": 4.5})
        assert block == {
            "agent_runs": 2,
            "approximate_tokens": 15 + 20,
            "fresh_tokens": 11 + 20,
            "cache_read_tokens": 4,
            "agent_requests": 2,
            "wall_seconds": 60,
            "closed_questions": {"requests": 3, "input_tokens": 900, "cost_usd": "0.01", "seconds": 4.5},
        }
        assert "closed_questions" not in costs.run_log_cost([one], None)
        assert costs.run_log_cost([], None)["wall_seconds"] == 0
        assert "| **all 2** | | 2 | 11 |" in costs.render_table([one, two])

    def test_the_project_directory_follows_the_harness_naming(self, tmp_path: Path) -> None:
        assert costs.project_directory(tmp_path, Path("/a/b.c")).name == "-a-b-c"
        assert costs.latest_session(tmp_path) is None


class TestSessionAgents:
    def test_the_launch_prompt_names_only_the_task_file(self, tmp_path: Path) -> None:
        task = tmp_path / "x.diff.md"
        assert launch_prompt(task) == f"Read {task}: it holds your whole task. Read no other file in that directory."

    def test_a_launch_line_gives_the_agent_the_prompt_and_the_answer_file(self, tmp_path: Path) -> None:
        line = launch_line(AgentTask("guard-x-reader-a", tmp_path / "t.md", tmp_path / "a.md"))
        assert line.split("\t") == ["launch", "guard-x-reader-a", launch_prompt(tmp_path / "t.md"), str(tmp_path / "a.md")]

    def test_an_agent_without_a_definition_is_refused(self, tmp_path: Path) -> None:
        (tmp_path / AGENTS_DIRECTORY).mkdir(parents=True)
        (tmp_path / AGENTS_DIRECTORY / "guard-a.md").write_text("---\nname: guard-a\n---\n")
        require_agent_definitions(tmp_path, ["guard-a"])
        with pytest.raises(MalformedRecord, match=r"no agent definition for guard-b, guard-c; run `.*write-reviewers`"):
            require_agent_definitions(tmp_path, ["guard-a", "guard-b", "guard-c"])

    def test_a_reader_task_is_the_instruction_and_the_diff(self) -> None:
        assert reader_task("diff --git a/a b/a\n+x\n") == PROMPT + "diff --git a/a b/a\n+x\n"
        assert reader_task("D") != reader_task("E")


@pytest.fixture
def blind_engine(engine_repository: Path) -> Path:
    config = base_config(
        surfaces={"guidance": ["README.md"]},
        guardrails={"explain-back": ["all"], "token-efficiency": ["guidance"]},
        agent_models={"default": OPUS, "by_agent": {"guard-explain-back-reader-a": HAIKU}},
        generated_files=["uv.lock"],
    )
    write_review_settings(engine_repository, config)
    git(engine_repository, "init", "-q", "-b", "main")
    write_reviewer_files(engine_repository)
    git(engine_repository, "add", "-A")
    git(engine_repository, "commit", "-q", "-m", "start")
    begin_change(engine_repository)
    readme = engine_repository / "README.md"
    readme.write_text(readme.read_text() + "\n## Added\n\nA new section.\n")
    return engine_repository


class TestExplainBack:
    def test_the_readers_share_one_task_holding_only_the_reviewed_diff(self, blind_engine: Path) -> None:
        (blind_engine / "uv.lock").write_text("generated\n")
        reading = explain_back(blind_engine, None, "WORKTREE", "explain-back")
        assert reading.reader_names == ("guard-explain-back-reader-a", "guard-explain-back-reader-b")
        diff = reading.task.removeprefix(PROMPT)
        assert reading.task.startswith(PROMPT) and diff.startswith("diff --git a/README.md")
        assert "+A new section." in diff and "uv.lock" not in diff

    def test_the_task_changes_with_the_diff(self, blind_engine: Path) -> None:
        before = explain_back(blind_engine, None, "WORKTREE", "explain-back").task
        readme = blind_engine / "README.md"
        readme.write_text(readme.read_text() + "Another line.\n")
        assert explain_back(blind_engine, None, "WORKTREE", "explain-back").task != before

    def test_a_checklist_guardrail_or_one_not_run_is_refused(self, blind_engine: Path) -> None:
        with pytest.raises(MalformedRecord, match="not a blind-reading"):
            explain_back(blind_engine, None, "WORKTREE", "token-efficiency")
        with pytest.raises(MalformedRecord, match="not selected"):
            explain_back(blind_engine, None, "WORKTREE", "standards-conformance")

    def test_readers_without_definitions_are_refused(self, blind_engine: Path) -> None:
        (blind_engine / AGENTS_DIRECTORY / "guard-explain-back-reader-b.md").unlink()
        with pytest.raises(MalformedRecord, match="no agent definition for guard-explain-back-reader-b"):
            explain_back(blind_engine, None, "WORKTREE", "explain-back")

    def test_the_command_writes_the_task_and_prints_a_launch_line_per_reader(
        self, blind_engine: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert review_main(["--root", str(blind_engine), "explain-back"]) == 0
        lines = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
        assert [line[:2] for line in lines] == [["launch", "guard-explain-back-reader-a"], ["launch", "guard-explain-back-reader-b"]]
        task = Path(lines[0][2].removeprefix("Read ").partition(":")[0])
        assert lines[0][2] == lines[1][2] == launch_prompt(task)
        assert task.read_text().startswith(PROMPT) and "+A new section." in task.read_text()
        assert task.parent.name == "guard-reports" and task.name.endswith(".explain-back.diff.md")
        assert Path(lines[0][3]).name.endswith(".explain-back-reader-a.md") and Path(lines[1][3]).name.endswith(".explain-back-reader-b.md")

    def test_a_reader_rendered_for_opencode_also_gets_its_headless_command(
        self, blind_engine: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        rendered = blind_engine / ".opencode" / "agents"
        rendered.mkdir(parents=True)
        (rendered / "guard-explain-back-reader-a.md").write_text("---\nmode: subagent\nmodel: provider/reader-model\n---\n\nExplain.\n")
        assert review_main(["--root", str(blind_engine), "explain-back"]) == 0
        lines = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
        assert [line[:2] for line in lines] == [
            ["launch", "guard-explain-back-reader-a"],
            ["headless", "guard-explain-back-reader-a"],
            ["launch", "guard-explain-back-reader-b"],
        ]
        harness, command = lines[1][2:]
        words = shlex.split(command)
        assert harness == "opencode"
        assert words[:3] == ["cd", str(blind_engine), "&&"]
        assert {
            "OPENCODE_DISABLE_PROJECT_CONFIG=1",
            "OPENCODE_DISABLE_CLAUDE_CODE=1",
            f"OPENCODE_CONFIG_DIR={blind_engine / '.opencode'}",
        } <= set(words)
        run = words[words.index("opencode") :]
        assert run[:4] == ["opencode", "run", "--standalone", "--archived"]
        assert run[run.index("--agent") + 1] == "guard-explain-back-reader-a" and run[run.index("--model") + 1] == "provider/reader-model"
        assert run[-3:] == [lines[0][2], ">", lines[0][3]]

    def test_an_opencode_definition_without_a_model_gets_no_headless_command(self, blind_engine: Path) -> None:
        rendered = blind_engine / ".opencode" / "agents"
        rendered.mkdir(parents=True)
        (rendered / "guard-explain-back-reader-a.md").write_text("---\nmode: subagent\n---\n\nExplain.\n")
        task = AgentTask("guard-explain-back-reader-a", blind_engine / "task.md", blind_engine / "answer.md")
        assert opencode_headless_line(blind_engine, task) is None
        assert opencode_headless_line(blind_engine, AgentTask("guard-explain-back-reader-b", task.task_path, task.answer_path)) is None

    def test_review_settings_still_naming_headless_are_refused(self, blind_engine: Path) -> None:
        add_configuration(blind_engine, "review", {"headless": {"command": ["claude", "-p"]}})
        assert review_main(["--root", str(blind_engine), "explain-back"]) == 2


def opted_in(repository: Path) -> None:
    """A repository holding its own members and grants, whose group opted in to the battery's cost report."""
    git(repository, "init", "-q", "-b", "main")
    write_as_old_file(repository, "group-configuration.yaml", {"advanced": {"measurement": {"battery_costs": True}}})
    identity = "workspace_uuid: 00000000-0000-4000-8000-000000000077\nworkspace_slug: group\nworkspace_name: Group\n"
    (repository / "workspace.yaml").write_text(identity)
    git(repository, "add", "-A")
    git(repository, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "opt in")


class TestReportCosts:
    def test_it_prints_the_table_and_the_cost_block(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repository = tmp_path / "repo"
        repository.mkdir()
        opted_in(repository)
        config_dir = tmp_path / "config"
        session = costs.project_directory(config_dir, repository) / "s1"
        (session / "subagents").mkdir(parents=True)
        (session.parent / "s1.jsonl").write_text("")
        (session / "subagents" / "a.meta.json").write_text(json.dumps({"agentType": "guard-one"}))
        (session / "subagents" / "a.jsonl").write_text(transcript_line("assistant", "2026-11-27T12:00:00Z", "r", TestCosts.USAGE) + "\n")
        hybrid = tmp_path / "hybrid.json"
        hybrid.write_text(json.dumps({"requests": 2, "input_tokens": 50, "cost_usd": "0.002", "seconds": 1}))
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(config_dir))
        assert review_main(["--root", str(repository), "report-costs", "--hybrid-report", str(hybrid)]) == 0
        out = capsys.readouterr().out
        assert "| guard-one |" in out and "agent_runs: 1" in out and "cost_usd: '0.002'" in out

    def test_with_no_session_it_says_so(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        opted_in(tmp_path)
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "none"))
        assert review_main(["--root", str(tmp_path), "report-costs"]) == 1
        hybrid = tmp_path / "hybrid.json"
        hybrid.write_text(json.dumps({"requests": 1, "input_tokens": 5, "cost_usd": "0", "seconds": 1}))
        assert review_main(["--root", str(tmp_path), "report-costs", "--hybrid-report", str(hybrid)]) == 0

    def test_a_time_without_an_offset_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit):
            review_main(["--root", str(tmp_path), "report-costs", "--since", "2026-11-27T12:00:00"])
