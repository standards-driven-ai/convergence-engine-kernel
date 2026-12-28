"""The run log record kind: written by `engine-review new-run-log`, checked by `engine-lint`."""

import datetime
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.lint.checks import Vocabularies, check_run_log
from convergence_engine_kernel.review.battery import write_run_log
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.run_log import RunLog, branch_slug, minute_in_utc, render_run_log, run_log_path
from tests.conftest import fixed_uuid, lint
from tests.test_review import OPUS, base_config, begin_change, git

VOCABULARIES = Vocabularies({"battery-modes": frozenset({"agentic", "hybrid"})})
RAN_AT = datetime.datetime(2026, 11, 27, 17, 40, tzinfo=datetime.UTC)
LOG_UUID = fixed_uuid(1, 7)
PATH = f"guard-log/2026-11-27-1740-kernel-review-checks-{LOG_UUID}.yaml"
LOG = RunLog(LOG_UUID, RAN_AT, "kernel/review-checks", "agentic", {"REGISTRY_SYNC": 1}, ("explain-back",), ("token-efficiency",))


def record(**changes: Any) -> dict[str, Any]:
    raw: dict[str, Any] = yaml.safe_load(render_run_log(LOG))
    raw.update(changes)
    return raw


class TestRender:
    def test_the_path_is_its_time_and_branch_then_its_uuid(self) -> None:
        assert run_log_path(LOG) == PATH
        assert branch_slug("Feature/Big_Change") == "feature-big-change" and branch_slug("///") == "detached"

    def test_a_rendered_log_is_clean(self) -> None:
        assert check_run_log(PATH, record(), VOCABULARIES) == []
        follows = fixed_uuid(2, 7)
        assert check_run_log(PATH, record(follows_run_log_uuid=follows, whole_rerun_reason="rebased onto main"), VOCABULARIES) == []
        assert check_run_log(PATH, record(follows_run_log_uuid=follows, reviewed_since="a" * 40), VOCABULARIES) == []
        assert check_run_log(PATH, record(cost={"agent_runs": 2}), VOCABULARIES) == []
        phases = {phase: {"fresh_tokens": 1, "cache_read_tokens": 2, "requests": 3} for phase in ("first_pass", "guardrails", "rework")}
        assert check_run_log(PATH, record(cost={"domain": "kernel", "phases": phases}), VOCABULARIES) == []

    def test_guardrails_that_did_not_block_appear_only_when_any_ran(self) -> None:
        assert "not_blocking" not in render_run_log(LOG)
        beside = RunLog(LOG.run_log_uuid, RAN_AT, "b", "agentic", {}, ("hidden-choice",), (), not_blocking=("hidden-choice",))
        rendered = yaml.safe_load(render_run_log(beside))
        assert rendered["guardrails"] == {"ran": ["hidden-choice"], "not_applicable": [], "not_blocking": ["hidden-choice"]}
        assert check_run_log(PATH.replace("kernel-review-checks", "b"), rendered, VOCABULARIES) == []

    def test_the_cost_block_appears_only_when_measured(self) -> None:
        assert "cost:" not in render_run_log(LOG)
        measured = RunLog(LOG.run_log_uuid, RAN_AT, "b", "agentic", {}, (), (), cost={"agent_runs": 1})
        assert yaml.safe_load(render_run_log(measured))["cost"] == {"agent_runs": 1}

    def test_logs_of_one_branch_in_one_minute_are_named_apart(self) -> None:
        same_minute = RunLog(fixed_uuid(2, 7), RAN_AT, LOG.branch, LOG.mode, {}, (), ())
        assert run_log_path(same_minute) != PATH

    def test_a_time_is_kept_to_the_minute_in_utc(self) -> None:
        moment = datetime.datetime(2026, 11, 27, 9, 40, 59, 5, tzinfo=datetime.timezone(datetime.timedelta(hours=-8)))
        assert minute_in_utc(moment) == RAN_AT


class TestLint:
    def test_a_time_with_another_offset_is_not_in_utc(self) -> None:
        pacific = RAN_AT.astimezone(datetime.timezone(datetime.timedelta(hours=-8)))
        findings = check_run_log(PATH, record(ran_at=pacific), VOCABULARIES)
        assert [(finding.check_id, finding.message) for finding in findings] == [
            ("TIME_IN_UTC", "ran_at is a time in UTC, written with Z (2026-12-04T11:36:00Z)")
        ]

    def test_a_written_log_holds_its_time_in_utc_with_z(self) -> None:
        log = yaml.safe_load(render_run_log(RunLog(fixed_uuid(1, 7), RAN_AT, "b", "agentic", {}, (), ())))
        assert "ran_at: 2026-11-27T17:40:00Z\n" in render_run_log(RunLog(fixed_uuid(1, 7), RAN_AT, "b", "agentic", {}, (), ()))
        assert log["ran_at"] == RAN_AT

    @pytest.mark.parametrize(
        "changes, message",
        [
            ({"run_log_uuid": fixed_uuid(1, 4)}, "version 7"),
            ({"ran_at": "yesterday"}, "in UTC"),
            ({"ran_at": RAN_AT + datetime.timedelta(minutes=1)}, "named"),
            ({"run_log_uuid": fixed_uuid(2, 7)}, "named"),
            ({"branch": ""}, "branch"),
            ({"mode": "fast"}, "battery-modes"),
            ({"lint": {"findings": {"REGISTRY_SYNC": 0}}}, "positive count"),
            ({"lint": {"count": 1}}, "lint holds findings"),
            ({"guardrails": {"ran": []}}, "ran, not_applicable and, optionally, not_blocking"),
            ({"guardrails": {"ran": [], "not_applicable": [], "skipped": []}}, "optionally, not_blocking"),
            ({"guardrails": {"ran": [], "not_applicable": [], "not_blocking": "x"}}, "guardrail slugs"),
            ({"guardrails": {"ran": ["a"], "not_applicable": [], "not_blocking": ["b"]}}, "only guardrails that ran"),
            ({"guardrails": {"ran": ["Not A Slug"], "not_applicable": []}}, "guardrail slugs"),
            ({"catches": [{"by": "explain-back", "class": "bad", "note": "n"}]}, "catches entry 1: class"),
            ({"catches": [{"by": "explain-back", "note": "n"}]}, "exactly by, class, note"),
            ({"catches": [{"by": "x y", "class": "violation", "note": "n"}]}, "by names"),
            ({"catches": [{"by": "x", "class": "violation", "note": "two\nlines"}]}, "note is one line"),
            ({"catches": "none"}, "catches is a list"),
            ({"cost": 3}, "cost is a mapping"),
            ({"cost": {"domain": ""}}, "cost.domain is one line"),
            ({"cost": {"phases": {"first_pass": {}}}}, "holds exactly first_pass, guardrails, rework"),
            (
                {"cost": {"phases": {phase: {"fresh_tokens": 1} for phase in ("first_pass", "guardrails", "rework")}}},
                "holds exactly fresh_tokens",
            ),
            (
                {
                    "cost": {
                        "phases": {
                            p: {"fresh_tokens": -1, "cache_read_tokens": 0, "requests": 0} for p in ("first_pass", "guardrails", "rework")
                        }
                    }
                },
                "whole numbers",
            ),
            ({"reviewed_head": "abc123"}, "reviewed_head must be a full, lowercase commit hash"),
            ({"reviewed_since": "A" * 40}, "reviewed_since must be a full, lowercase commit hash"),
            ({"follows_run_log_uuid": fixed_uuid(2, 4)}, "follows_run_log_uuid is a lowercase version 7 UUID"),
            ({"follows_run_log_uuid": fixed_uuid(2, 7), "whole_rerun_reason": "two\nlines"}, "whole_rerun_reason is one line"),
            ({"whole_rerun_reason": "rebased"}, "only on a whole run"),
            (
                {"follows_run_log_uuid": fixed_uuid(2, 7), "reviewed_since": "a" * 40, "whole_rerun_reason": "rebased"},
                "only on a whole run",
            ),
            ({"colour": "blue"}, "allow-list"),
        ],
    )
    def test_each_breach_is_reported(self, changes: dict[str, Any], message: str) -> None:
        findings = check_run_log(PATH, record(**changes), VOCABULARIES)
        assert findings and all(finding.check_id == "RUN_LOG" for finding in findings)
        assert any(message in finding.message for finding in findings), findings

    def test_the_uuid_comes_first_and_the_shape_is_a_mapping(self) -> None:
        reordered = {"branch": "b", **record()}
        assert "comes first" in check_run_log(PATH, reordered, VOCABULARIES)[0].message
        assert "YAML mapping" in check_run_log(PATH, [], VOCABULARIES)[0].message
        missing = record()
        del missing["mode"]
        assert "missing fields ['mode']" in check_run_log(PATH, missing, VOCABULARIES)[0].message

    def test_the_repository_lint_reads_every_log_and_refuses_a_shared_uuid(self, engine_repository: Path) -> None:
        directory = engine_repository / "guard-log"
        directory.mkdir()
        (directory / PATH.removeprefix("guard-log/")).write_text(render_run_log(LOG))
        assert lint(engine_repository) == []
        (directory / f"2026-11-27-1740-other-{LOG_UUID}.yaml").write_text(render_run_log(LOG).replace("kernel/review-checks", "other"))
        (directory / "2026-11-27-1741-broken.yaml").write_text("a: [\n")
        (directory / "2026-11-27-1740-unnamed.yaml").write_text(render_run_log(LOG).replace(LOG_UUID, fixed_uuid(3, 7)))
        found = {(f.check_id, f.path) for f in lint(engine_repository)}
        assert ("UUID_UNIQUE", PATH) in found
        assert ("RUN_LOG", "guard-log/2026-11-27-1741-broken.yaml") in found
        assert ("RUN_LOG", "guard-log/2026-11-27-1740-unnamed.yaml") in found


def write_log_now(root: str) -> str:
    """One `engine-review new-run-log`, as a separate process makes it, in the same minute as every other."""
    return write_run_log(Path(root), None, "agentic", {}, None, RAN_AT).name


@pytest.fixture
def logged_engine(engine_repository: Path) -> Path:
    config = base_config(
        surfaces={"records": ["decisions/**"]},
        guardrails={"standards-conformance": ["all"], "token-efficiency": ["records"]},
        agent_models={"default": OPUS},
    )
    (engine_repository / ".engine-review.yaml").write_text(yaml.safe_dump(config))
    git(engine_repository, "init", "-q", "-b", "main")
    git(engine_repository, "add", "-A")
    git(engine_repository, "commit", "-q", "-m", "start")
    begin_change(engine_repository)
    (engine_repository / "README.md").write_text("changed\n")
    return engine_repository


class TestNewRunLog:
    def test_it_writes_a_clean_log_from_the_scope(self, logged_engine: Path) -> None:
        path = write_run_log(logged_engine, None, None, {"FORBIDDEN_TERM": 2}, {"agent_runs": 1}, RAN_AT, lambda: fixed_uuid(5, 7))
        assert path.relative_to(logged_engine).as_posix() == f"guard-log/2026-11-27-1740-change-{fixed_uuid(5, 7)}.yaml"
        written = yaml.safe_load(path.read_text())
        assert written["guardrails"] == {"ran": ["standards-conformance"], "not_applicable": ["token-efficiency"]}
        assert (written["mode"], written["lint"], written["cost"]) == ("agentic", {"findings": {"FORBIDDEN_TERM": 2}}, {"agent_runs": 1})
        assert lint(logged_engine) == []

    def test_it_records_the_head_reviewed_for_the_next_re_run(self, logged_engine: Path) -> None:
        git(logged_engine, "commit", "-q", "-am", "the change")
        head = git(logged_engine, "rev-parse", "HEAD").strip()
        written = yaml.safe_load(write_run_log(logged_engine, None, None, {}, None, RAN_AT).read_text())
        assert written["reviewed_head"] == head and "reviewed_since" not in written
        assert lint(logged_engine) == []

    def test_a_re_runs_log_records_where_it_started_and_what_the_fix_selected(self, logged_engine: Path) -> None:
        git(logged_engine, "commit", "-q", "-am", "the change")
        reviewed_head = git(logged_engine, "rev-parse", "HEAD").strip()
        (logged_engine / "decisions" / "fixed.md").write_text("# Fixed\n")
        git(logged_engine, "add", "-A")
        git(logged_engine, "commit", "-q", "-m", "the fix")
        fixed_head = git(logged_engine, "rev-parse", "HEAD").strip()
        written = yaml.safe_load(write_run_log(logged_engine, None, None, {}, None, RAN_AT, since_reviewed_head=reviewed_head).read_text())
        assert (written["reviewed_head"], written["reviewed_since"]) == (fixed_head, reviewed_head)
        assert written["guardrails"] == {"ran": ["standards-conformance", "token-efficiency"], "not_applicable": []}
        readme_only = yaml.safe_load(write_run_log(logged_engine, None, None, {}, None, RAN_AT, head="HEAD~1").read_text())
        assert readme_only["reviewed_head"] == reviewed_head
        assert readme_only["guardrails"] == {"ran": ["standards-conformance"], "not_applicable": ["token-efficiency"]}

    def test_the_command_takes_since_and_refuses_a_commit_not_under_the_head(
        self, logged_engine: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        git(logged_engine, "commit", "-q", "-am", "the change")
        reviewed_head = git(logged_engine, "rev-parse", "HEAD").strip()
        assert review_main(["--root", str(logged_engine), "new-run-log", "--since-reviewed-head", reviewed_head]) == 0
        written = yaml.safe_load((logged_engine / capsys.readouterr().out.strip()).read_text())
        assert written["reviewed_since"] == reviewed_head
        git(logged_engine, "checkout", "-q", "-b", "elsewhere", "main")
        git(logged_engine, "commit", "-q", "--allow-empty", "-m", "beside")
        elsewhere = git(logged_engine, "rev-parse", "HEAD").strip()
        git(logged_engine, "checkout", "-q", "change")
        assert review_main(["--root", str(logged_engine), "new-run-log", "--since-reviewed-head", elsewhere]) == 2
        assert f"({elsewhere[:12]}) is not an ancestor of HEAD" in capsys.readouterr().err

    def test_an_unknown_mode_or_a_minted_uuid_already_named_is_refused(self, logged_engine: Path) -> None:
        with pytest.raises(InvalidArgument, match="battery-modes"):
            write_run_log(logged_engine, None, "fast", {}, None, RAN_AT)
        write_run_log(logged_engine, None, "agentic", {}, None, RAN_AT, lambda: LOG_UUID)
        with pytest.raises(InvalidArgument, match="already exists"):
            write_run_log(logged_engine, None, "agentic", {}, None, RAN_AT, lambda: LOG_UUID)

    def test_each_run_after_the_first_links_the_branchs_previous_run_of_this_change(self, logged_engine: Path) -> None:
        git(logged_engine, "commit", "-q", "-am", "the change")
        first = yaml.safe_load(write_run_log(logged_engine, None, None, {}, None, RAN_AT, lambda: fixed_uuid(5, 7)).read_text())
        assert "follows_run_log_uuid" not in first
        git(logged_engine, "add", "-A")
        git(logged_engine, "commit", "-q", "-m", "first run log")
        reviewed_head = first["reviewed_head"]
        later = RAN_AT + datetime.timedelta(minutes=5)
        re_run = yaml.safe_load(
            write_run_log(
                logged_engine, None, None, {}, None, later, lambda: fixed_uuid(6, 7), since_reviewed_head=reviewed_head
            ).read_text()
        )
        assert (re_run["follows_run_log_uuid"], re_run["reviewed_since"]) == (fixed_uuid(5, 7), reviewed_head)
        whole = yaml.safe_load(
            write_run_log(
                logged_engine,
                None,
                None,
                {},
                None,
                later + datetime.timedelta(minutes=5),
                lambda: fixed_uuid(7, 7),
                whole_rerun_reason="rebased",
            ).read_text()
        )
        assert (whole["follows_run_log_uuid"], whole["whole_rerun_reason"]) == (fixed_uuid(6, 7), "rebased")
        assert "reviewed_since" not in whole
        assert lint(logged_engine) == []

    def test_run_logs_of_another_branch_or_already_on_the_base_are_not_followed(self, logged_engine: Path) -> None:
        git(logged_engine, "checkout", "-q", "main")
        (logged_engine / "guard-log").mkdir(exist_ok=True)
        (logged_engine / "guard-log" / f"2026-11-27-1700-change-{fixed_uuid(8, 7)}.yaml").write_text("{}\n")
        git(logged_engine, "add", "-A")
        git(logged_engine, "commit", "-q", "-m", "a merged change's log")
        git(logged_engine, "checkout", "-q", "change")
        git(logged_engine, "rebase", "-q", "main")
        (logged_engine / "guard-log" / f"2026-11-27-1730-other-{fixed_uuid(9, 7)}.yaml").write_text("{}\n")
        written = yaml.safe_load(write_run_log(logged_engine, None, None, {}, None, RAN_AT).read_text())
        assert "follows_run_log_uuid" not in written

    def test_a_whole_rerun_reason_is_refused_where_it_is_not_a_whole_rerun(self, logged_engine: Path) -> None:
        with pytest.raises(InvalidArgument, match="whole-rerun-reason"):
            write_run_log(logged_engine, None, None, {}, None, RAN_AT, whole_rerun_reason="rebased")
        git(logged_engine, "commit", "-q", "-am", "the change")
        reviewed_head = yaml.safe_load(write_run_log(logged_engine, None, None, {}, None, RAN_AT).read_text())["reviewed_head"]
        with pytest.raises(InvalidArgument, match="whole-rerun-reason"):
            write_run_log(logged_engine, None, None, {}, None, RAN_AT, since_reviewed_head=reviewed_head, whole_rerun_reason="rebased")

    def test_the_command_takes_a_whole_rerun_reason(self, logged_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        write_run_log(logged_engine, None, None, {}, None, RAN_AT, lambda: fixed_uuid(5, 7))
        assert review_main(["--root", str(logged_engine), "new-run-log", "--whole-rerun-reason", "rebased"]) == 0
        written = yaml.safe_load((logged_engine / capsys.readouterr().out.strip()).read_text())
        assert (written["follows_run_log_uuid"], written["whole_rerun_reason"]) == (fixed_uuid(5, 7), "rebased")

    def test_two_logs_on_one_branch_in_one_minute_are_both_written(self, logged_engine: Path) -> None:
        first = write_run_log(logged_engine, None, "agentic", {}, None, RAN_AT)
        second = write_run_log(logged_engine, None, "agentic", {}, None, RAN_AT)
        assert first != second and all(path.name.startswith("2026-11-27-1740-change-") for path in (first, second))
        assert lint(logged_engine) == []

    def test_logs_written_at_once_in_one_minute_each_get_their_own_file(self, logged_engine: Path) -> None:
        writers = 8
        with ProcessPoolExecutor(max_workers=writers, mp_context=multiprocessing.get_context("spawn")) as pool:
            names = list(pool.map(write_log_now, [str(logged_engine)] * writers))
        assert len(set(names)) == writers and all(name.startswith("2026-11-27-1740-change-") for name in names)
        assert sorted(entry.name for entry in (logged_engine / "guard-log").iterdir() if not entry.name.startswith(".")) == sorted(names)
        assert lint(logged_engine) == []

    def test_the_command_reads_lint_counts_and_a_cost_file(self, logged_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        cost = logged_engine / "cost.yaml"
        cost.write_text("cost:\n  agent_runs: 3\n")
        arguments = ["--root", str(logged_engine), "new-run-log", "--mode", "hybrid", "--lint-finding", "RUN_LOG=1", "--cost", str(cost)]
        assert review_main(arguments) == 0
        written = yaml.safe_load((logged_engine / capsys.readouterr().out.strip()).read_text())
        assert (written["mode"], written["lint"]["findings"], written["cost"]) == ("hybrid", {"RUN_LOG": 1}, {"agent_runs": 3})

    def test_a_malformed_count_or_cost_file_is_refused(self, logged_engine: Path) -> None:
        with pytest.raises(SystemExit):
            review_main(["--root", str(logged_engine), "new-run-log", "--lint-finding", "RUN_LOG=0"])
        cost = logged_engine / "cost.yaml"
        cost.write_text("agent_runs: 3\n")
        assert review_main(["--root", str(logged_engine), "new-run-log", "--cost", str(cost)]) == 2


class TestBacklogOnlyRunLog:
    """On a backlog-only request the battery runs lint and only the privacy and external-claims guardrails, so its run log
    lists only those as run and every other selected guardrail as not applicable (`guideline:review-battery` § Selecting
    Guardrails)."""

    @pytest.fixture
    def backlog_engine(self, engine_repository: Path) -> Path:
        every = ["all"]
        config = base_config(
            surfaces={"records": ["decisions/**"]},
            guardrails={
                "standards-conformance": every,
                "token-efficiency": every,
                "privacy-and-forbidden-names": every,
                "external-claims": every,
            },
            agent_models={"default": OPUS},
        )
        (engine_repository / ".engine-review.yaml").write_text(yaml.safe_dump(config))
        git(engine_repository, "init", "-q", "-b", "main")
        git(engine_repository, "add", "-A")
        git(engine_repository, "commit", "-q", "-m", "start")
        begin_change(engine_repository)
        (engine_repository / "backlog" / "a-backlog-item.md").write_text("# A backlog item\n")
        git(engine_repository, "add", "-A")
        git(engine_repository, "commit", "-q", "-m", "a backlog item")
        return engine_repository

    def test_the_log_lists_only_the_guardrails_that_ran(self, backlog_engine: Path) -> None:
        written = yaml.safe_load(write_run_log(backlog_engine, None, None, {}, None, RAN_AT).read_text())
        assert sorted(written["guardrails"]["ran"]) == ["external-claims", "privacy-and-forbidden-names"]
        assert sorted(written["guardrails"]["not_applicable"]) == ["standards-conformance", "token-efficiency"]

    def test_through_the_command_too(self, backlog_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert review_main(["--root", str(backlog_engine), "new-run-log"]) == 0
        written = yaml.safe_load((backlog_engine / capsys.readouterr().out.strip()).read_text())
        assert sorted(written["guardrails"]["ran"]) == ["external-claims", "privacy-and-forbidden-names"]

    def test_a_request_changing_more_than_backlog_items_lists_every_guardrail_it_selects(self, backlog_engine: Path) -> None:
        (backlog_engine / "README.md").write_text("changed\n")
        written = yaml.safe_load(write_run_log(backlog_engine, None, None, {}, None, RAN_AT).read_text())
        assert sorted(written["guardrails"]["ran"]) == [
            "external-claims",
            "privacy-and-forbidden-names",
            "standards-conformance",
            "token-efficiency",
        ]
