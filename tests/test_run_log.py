"""The run log record kind: written by `engine-review new-run-log`, checked by `engine-lint`."""

import argparse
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
from convergence_engine_kernel.review.cli import guardrail_findings, run_start_path
from convergence_engine_kernel.review.cli import main as review_main
from convergence_engine_kernel.review.costs import NOT_MEASURED
from convergence_engine_kernel.review.run_log import (
    ChangeSize,
    ReviewedRange,
    RunLog,
    branch_slug,
    minute_in_utc,
    render_run_log,
    run_log_path,
)
from convergence_engine_kernel.review.run_start import record_run_start
from tests.conftest import fixed_uuid, lint
from tests.test_review import OPUS, base_config, begin_change, git

TURN_CLASSES = frozenset({"read-change", "list-change", "read-reference", "report"})
VOCABULARIES = Vocabularies(
    {
        "battery-modes": frozenset({"agentic", "hybrid"}),
        "run-passes": frozenset({"first", "rerun-after-fixes"}),
        "turn-classes": TURN_CLASSES,
    }
)
RAN_AT = datetime.datetime(2026, 11, 27, 17, 40, tzinfo=datetime.UTC)
LOG_UUID = fixed_uuid(1, 7)
PATH = f"guard-log/2026-11-27-1740-kernel-review-checks-{LOG_UUID}.yaml"
SINCE, HEAD, KERNEL = "a" * 40, "b" * 40, "c" * 40
FOUND = {"standards-conformance": {"violation": 1, "advisory": 2}}
FINDINGS = ("--findings", "standards-conformance=")
NONE_FOUND = {"violation": 0, "escalation": 0, "pending-approval": 0, "advisory": 0}
ONE_REASON = {"explain-back": "1 reviewed path(s) on its surfaces (all)"}
REASONS = {"explain-back": "1 reviewed path(s) on its surfaces (all)", "token-efficiency": "no reviewed path on its surfaces (records)"}
TOTALS = {
    "requests": 3,
    "input_tokens": 10,
    "cache_write_5m_tokens": 200,
    "cache_write_1h_tokens": 0,
    "cache_read_tokens": 9000,
    "output_tokens": 40,
}
REVIEWER = {
    "guardrail": "explain-back",
    "agent_type": "general-purpose",
    "model": OPUS,
    "effort": "medium",
    **TOTALS,
    "first_request_tokens": 3000,
    "seconds": 95,
    "tool_calls": 4,
    "help_calls": 1,
    "reading": {kind: {"files": 1, "approximate_tokens": 100} for kind in ("change", "battery", "reference", "other")},
    "turns_by_class": {"read-change": {"turns": 2, "in_a_row": 1}, "report": {"turns": 1, "in_a_row": 0}},
}
MEASURED = {"measured": True, "totals": TOTALS, "reviewers": [REVIEWER]}
TIME = {"active_seconds": 95, "elapsed_seconds": 95, "paused_seconds": 0, "pause_threshold_minutes": 10}


def run_log(**changes: Any) -> RunLog:
    fields: dict[str, Any] = {
        "run_log_uuid": LOG_UUID,
        "ran_at": RAN_AT,
        "branch": "kernel/review-checks",
        "mode": "agentic",
        "lint_findings": {"REGISTRY_SYNC": 1},
        "ran": ("explain-back",),
        "not_applicable": ("token-efficiency",),
        "reviewed": ReviewedRange(SINCE, HEAD),
        "change_size": ChangeSize(1, 3, 2),
        "kernel_commit": KERNEL,
        "guardrail_findings": {"explain-back": {"violation": 1, "advisory": 2}},
        "selection_reasons": REASONS,
        "cost": MEASURED,
        "time": TIME,
    }
    return RunLog(**(fields | changes))


LOG = run_log()


def record(**changes: Any) -> dict[str, Any]:
    raw: dict[str, Any] = yaml.safe_load(render_run_log(LOG))
    raw.update(changes)
    return raw


def version_one(**changes: Any) -> dict[str, Any]:
    """A log written before schema version 2: no version stated, cost optional."""
    raw: dict[str, Any] = {
        "run_log_uuid": LOG_UUID,
        "ran_at": RAN_AT,
        "branch": "kernel/review-checks",
        "mode": "agentic",
        "lint": {"findings": {"REGISTRY_SYNC": 1}},
        "guardrails": {"ran": ["explain-back"], "not_applicable": ["token-efficiency"]},
        "catches": [],
    }
    raw.update(changes)
    return raw


class TestRender:
    def test_the_path_is_its_time_and_branch_then_its_uuid(self) -> None:
        assert run_log_path(LOG) == PATH
        assert branch_slug("Feature/Big_Change") == "feature-big-change" and branch_slug("///") == "detached"

    def test_a_rendered_log_is_clean_and_states_its_version(self) -> None:
        assert check_run_log(PATH, record(), VOCABULARIES) == []
        rendered = record()
        assert list(rendered)[:2] == ["run_log_uuid", "record_schema_version"] and rendered["record_schema_version"] == 2
        assert (rendered["reviewed_since"], rendered["reviewed_head"], rendered["run_pass"]) == (SINCE, HEAD, "first")
        assert rendered["change_size"] == {"files_changed": 1, "lines_added": 3, "lines_removed": 2}
        assert rendered["guardrails"]["reasons"] == REASONS and rendered["cost"] == MEASURED and rendered["time"] == TIME
        phases = {phase: {"fresh_tokens": 1, "cache_read_tokens": 2, "requests": 3} for phase in ("first_pass", "guardrails", "rework")}
        assert check_run_log(PATH, record(cost={**MEASURED, "domain": "kernel", "phases": phases}), VOCABULARIES) == []

    def test_a_log_written_before_version_two_stays_valid(self) -> None:
        assert check_run_log(PATH, version_one(), VOCABULARIES) == []
        assert check_run_log(PATH, version_one(cost={"agent_runs": 2}, reviewed_head=HEAD), VOCABULARIES) == []

    def test_guardrails_that_did_not_block_appear_only_when_any_ran(self) -> None:
        assert "not_blocking" not in render_run_log(LOG)
        beside = run_log(branch="b", ran=("explain-back",), not_applicable=(), not_blocking=("explain-back",), selection_reasons=REASONS)
        rendered = yaml.safe_load(render_run_log(beside))
        assert rendered["guardrails"] == {
            "ran": ["explain-back"],
            "not_applicable": [],
            "not_blocking": ["explain-back"],
            "reasons": {"explain-back": REASONS["explain-back"]},
            "findings": {"explain-back": {"violation": 1, "escalation": 0, "pending-approval": 0, "advisory": 2}},
        }
        assert check_run_log(PATH.replace("kernel-review-checks", "b"), rendered, VOCABULARIES) == []

    def test_a_run_not_measured_says_so_and_carries_no_time(self) -> None:
        rendered = yaml.safe_load(render_run_log(run_log(cost=NOT_MEASURED, time=None)))
        assert rendered["cost"] == {"measured": False} and "time" not in rendered
        assert check_run_log(PATH, rendered, VOCABULARIES) == []

    def test_a_re_run_names_the_run_it_follows(self) -> None:
        earlier = fixed_uuid(9, 7)
        rendered = yaml.safe_load(render_run_log(run_log(reviewed=ReviewedRange(SINCE, HEAD, earlier))))
        assert (rendered["run_pass"], rendered["rerun_of_run_log_uuid"]) == ("rerun-after-fixes", earlier)
        assert check_run_log(PATH, rendered, VOCABULARIES) == []

    def test_logs_of_one_branch_in_one_minute_are_named_apart(self) -> None:
        same_minute = run_log(run_log_uuid=fixed_uuid(2, 7))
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
        log = yaml.safe_load(render_run_log(LOG))
        assert "ran_at: 2026-11-27T17:40:00Z\n" in render_run_log(LOG)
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
            ({"colour": "blue"}, "allow-list"),
        ],
    )
    def test_each_breach_is_reported(self, changes: dict[str, Any], message: str) -> None:
        findings = check_run_log(PATH, version_one(**changes), VOCABULARIES)
        assert findings and all(finding.check_id == "RUN_LOG" for finding in findings)
        assert any(message in finding.message for finding in findings), findings

    @pytest.mark.parametrize(
        "changes, message",
        [
            ({"record_schema_version": 3}, "schema version, 1 to 2"),
            ({"record_schema_version": True}, "schema version, 1 to 2"),
            ({"change_size": None}, "change_size holds exactly"),
            ({"change_size": {"files_changed": 1, "lines_added": -1, "lines_removed": 0}}, "change_size counts are whole numbers"),
            ({"run_pass": "second"}, "registry:run-passes"),
            ({"run_pass": "rerun-after-fixes"}, "rerun_of_run_log_uuid is given exactly when"),
            ({"rerun_of_run_log_uuid": fixed_uuid(9, 7)}, "rerun_of_run_log_uuid is given exactly when"),
            ({"run_pass": "rerun-after-fixes", "rerun_of_run_log_uuid": fixed_uuid(9, 4)}, "version 7 UUID"),
            ({"guardrails": {"ran": ["explain-back"], "not_applicable": []}}, "ran, not_applicable, reasons"),
            (
                {"guardrails": {"ran": ["explain-back"], "not_applicable": [], "reasons": {}, "findings": {"explain-back": NONE_FOUND}}},
                "gives each guardrail",
            ),
            (
                {
                    "guardrails": {
                        "ran": ["explain-back"],
                        "not_applicable": [],
                        "reasons": {"explain-back": "a\nb"},
                        "findings": {"explain-back": NONE_FOUND},
                    }
                },
                "one line",
            ),
            ({"guardrails": {"ran": ["explain-back"], "not_applicable": [], "reasons": ONE_REASON}}, "reasons, findings"),
            (
                {"guardrails": {"ran": ["explain-back"], "not_applicable": [], "reasons": ONE_REASON, "findings": {}}},
                "and only those, its findings",
            ),
            (
                {
                    "guardrails": {
                        "ran": ["explain-back"],
                        "not_applicable": [],
                        "reasons": ONE_REASON,
                        "findings": {"explain-back": {"violation": 1}},
                    }
                },
                "guardrails.findings.explain-back holds exactly violation, escalation, pending-approval, advisory",
            ),
            (
                {
                    "guardrails": {
                        "ran": ["explain-back"],
                        "not_applicable": [],
                        "reasons": ONE_REASON,
                        "findings": {"explain-back": {**NONE_FOUND, "advisory": -1}},
                    }
                },
                "guardrails.findings.explain-back counts are whole numbers",
            ),
            ({"cost": {"agent_runs": 1}}, "a measured cost, or exactly {measured: false}"),
            ({"cost": {"measured": False, "totals": TOTALS}}, "a measured cost, or exactly {measured: false}"),
            ({"cost": {**MEASURED, "approximate_tokens": 5}}, "a measured cost holds measured, totals, reviewers"),
            ({"cost": {**MEASURED, "totals": {**TOTALS, "cache_read_tokens": 0}}}, "counts no cache reads"),
            ({"cost": {**MEASURED, "totals": {"requests": 1}}}, "cost.totals holds exactly"),
            ({"cost": {**MEASURED, "reviewers": []}}, "lists each reviewer"),
            ({"cost": {**MEASURED, "reviewers": [{**REVIEWER, "session_id": "s"}]}}, "entry 1: holds guardrail"),
            ({"cost": {**MEASURED, "reviewers": [{**REVIEWER, "guardrail": "Not A Slug"}]}}, "entry 1: guardrail is the slug"),
            ({"cost": {**MEASURED, "reviewers": [{**REVIEWER, "model": ""}]}}, "one line each"),
            ({"kernel_commit": "c9d5310"}, "kernel_commit must be a full, lowercase commit hash"),
            (
                {"cost": {**MEASURED, "reviewers": [{**REVIEWER, "turns_by_class": {"pondering": {"turns": 1, "in_a_row": 0}}}]}},
                "classes of registry:turn-classes",
            ),
            ({"cost": {**MEASURED, "reviewers": [{**REVIEWER, "turns_by_class": {}}]}}, "classes of registry:turn-classes"),
            (
                {"cost": {**MEASURED, "reviewers": [{**REVIEWER, "turns_by_class": {"report": {"turns": 1}}}]}},
                "turns_by_class.report holds exactly",
            ),
            (
                {"cost": {**MEASURED, "reviewers": [{**REVIEWER, "turns_by_class": {"report": {"turns": 2, "in_a_row": 2}}}]}},
                "fewer turns in a row than turns",
            ),
            (
                {"cost": {**MEASURED, "reviewers": [{**REVIEWER, "turns_by_class": {"report": {"turns": 0, "in_a_row": 0}}}]}},
                "at least one turn",
            ),
            (
                {"cost": {**MEASURED, "reviewers": [{k: v for k, v in REVIEWER.items() if k != "turns_by_class"}]}},
                "reading and turns_by_class are required",
            ),
            ({"cost": {**MEASURED, "reviewers": [{**REVIEWER, "seconds": 1.5}]}}, "whole numbers"),
            ({"time": {**TIME, "paused_seconds": -1}}, "time counts are whole numbers"),
            ({"time": {"active_seconds": 1}}, "time holds exactly"),
            ({"cost": {"measured": False}}, "time is given exactly when the cost is measured"),
        ],
    )
    def test_each_version_two_breach_is_reported(self, changes: dict[str, Any], message: str) -> None:
        findings = check_run_log(PATH, record(**changes), VOCABULARIES)
        assert findings and all(finding.check_id == "RUN_LOG" for finding in findings)
        assert any(message in finding.message for finding in findings), findings

    @pytest.mark.parametrize("field", ["reviewed_since", "reviewed_head", "run_pass", "change_size", "kernel_commit", "cost"])
    def test_version_two_requires_what_changed_and_the_cost(self, field: str) -> None:
        raw = record()
        del raw[field]
        assert any(f"requires {field}" in finding.message for finding in check_run_log(PATH, raw, VOCABULARIES))

    @pytest.mark.parametrize("field", ["run_pass", "change_size", "time", "rerun_of_run_log_uuid", "kernel_commit"])
    def test_a_version_one_log_holds_no_version_two_field(self, field: str) -> None:
        assert "allow-list" in check_run_log(PATH, version_one(**{field: 1}), VOCABULARIES)[0].message

    def test_the_uuid_comes_first_and_the_shape_is_a_mapping(self) -> None:
        reordered = {"branch": "b", **version_one()}
        assert "comes first" in check_run_log(PATH, reordered, VOCABULARIES)[0].message
        assert "YAML mapping" in check_run_log(PATH, [], VOCABULARIES)[0].message
        missing = version_one()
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
    return write_run_log(Path(root), None, "agentic", {}, NOT_MEASURED, RAN_AT, guardrail_findings=FOUND).name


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
    (engine_repository / "README.md").write_text("changed\nand more\n")
    assert review_main(["--root", str(engine_repository), "start-run"]) == 0
    return engine_repository


def written(path: Path) -> dict[str, Any]:
    loaded: dict[str, Any] = yaml.safe_load(path.read_text())
    return loaded


class TestNewRunLog:
    def test_it_writes_a_clean_log_from_the_scope(self, logged_engine: Path) -> None:
        findings = {"FORBIDDEN_TERM": 2}
        uuid = lambda: fixed_uuid(5, 7)  # noqa: E731
        path = write_run_log(
            logged_engine,
            None,
            None,
            findings,
            MEASURED,
            RAN_AT,
            uuid,
            time=TIME,
            read_kernel_commit=lambda: KERNEL,
            guardrail_findings=FOUND,
        )
        assert written(path)["kernel_commit"] == KERNEL
        assert path.relative_to(logged_engine).as_posix() == f"guard-log/2026-11-27-1740-change-{fixed_uuid(5, 7)}.yaml"
        log = written(path)
        assert log["guardrails"] == {
            "ran": ["standards-conformance"],
            "not_applicable": ["token-efficiency"],
            "reasons": {
                "standards-conformance": "1 reviewed path(s) on its surfaces (all)",
                "token-efficiency": "no reviewed path on its surfaces (records)",
            },
            "findings": {"standards-conformance": {"violation": 1, "escalation": 0, "pending-approval": 0, "advisory": 2}},
        }
        assert (log["mode"], log["lint"], log["cost"], log["time"]) == ("agentic", {"findings": {"FORBIDDEN_TERM": 2}}, MEASURED, TIME)
        readme_lines = len(git(logged_engine, "show", "main:README.md").splitlines())
        assert log["change_size"] == {"files_changed": 1, "lines_added": 2, "lines_removed": readme_lines}
        assert lint(logged_engine) == []

    def test_a_first_pass_starts_from_the_merge_base(self, logged_engine: Path) -> None:
        git(logged_engine, "commit", "-q", "-am", "the change")
        head = git(logged_engine, "rev-parse", "HEAD").strip()
        merge_base = git(logged_engine, "merge-base", "main", "HEAD").strip()
        log = written(write_run_log(logged_engine, None, None, {}, NOT_MEASURED, RAN_AT, guardrail_findings=FOUND))
        assert (log["reviewed_since"], log["reviewed_head"], log["run_pass"]) == (merge_base, head, "first")
        assert "rerun_of_run_log_uuid" not in log and log["cost"] == {"measured": False} and "time" not in log
        assert lint(logged_engine) == []

    def test_a_re_runs_log_names_the_run_it_follows_and_counts_only_the_fix(self, logged_engine: Path) -> None:
        git(logged_engine, "commit", "-q", "-am", "the change")
        reviewed_head = git(logged_engine, "rev-parse", "HEAD").strip()
        first = written(
            write_run_log(logged_engine, None, None, {}, NOT_MEASURED, RAN_AT, lambda: fixed_uuid(3, 7), guardrail_findings=FOUND)
        )
        (logged_engine / "decisions" / "fixed.md").write_text("# Fixed\n")
        git(logged_engine, "add", "-A")
        git(logged_engine, "commit", "-q", "-m", "the fix")
        fixed_head = git(logged_engine, "rev-parse", "HEAD").strip()
        log = written(
            write_run_log(
                logged_engine,
                None,
                None,
                {},
                NOT_MEASURED,
                RAN_AT,
                since_reviewed_head=reviewed_head,
                guardrail_findings={"standards-conformance": {}, "token-efficiency": {"advisory": 1}},
            )
        )
        assert log["guardrails"]["findings"]["token-efficiency"] == {**NONE_FOUND, "advisory": 1}
        assert (log["reviewed_head"], log["reviewed_since"]) == (fixed_head, reviewed_head)
        assert (log["run_pass"], log["rerun_of_run_log_uuid"]) == ("rerun-after-fixes", first["run_log_uuid"])
        assert log["change_size"]["files_changed"] == 2  # the fix and the earlier run's log, both since the head reviewed
        assert log["change_size"]["lines_removed"] == 0
        assert log["guardrails"]["ran"] == ["standards-conformance", "token-efficiency"]
        readme_only = written(write_run_log(logged_engine, None, None, {}, NOT_MEASURED, RAN_AT, head="HEAD~1", guardrail_findings=FOUND))
        assert readme_only["reviewed_head"] == reviewed_head
        assert readme_only["guardrails"]["not_applicable"] == ["token-efficiency"]

    def test_a_re_run_whose_earlier_run_is_not_logged_is_refused(self, logged_engine: Path) -> None:
        git(logged_engine, "commit", "-q", "-am", "the change")
        reviewed_head = git(logged_engine, "rev-parse", "HEAD").strip()
        with pytest.raises(InvalidArgument, match=f"records reviewed_head {reviewed_head[:12]}"):
            write_run_log(logged_engine, None, None, {}, NOT_MEASURED, RAN_AT, since_reviewed_head=reviewed_head, guardrail_findings=FOUND)

    @pytest.mark.parametrize(
        "given, message",
        [
            ({}, r"missing \['standards-conformance'\], not run none"),
            ({**FOUND, "token-efficiency": {}}, r"missing none, not run \['token-efficiency'\]"),
        ],
    )
    def test_findings_are_given_for_each_guardrail_that_ran_and_only_those(
        self, logged_engine: Path, given: dict[str, dict[str, int]], message: str
    ) -> None:
        with pytest.raises(InvalidArgument, match=message):
            write_run_log(logged_engine, None, None, {}, NOT_MEASURED, RAN_AT, guardrail_findings=given)

    def test_findings_are_read_as_guardrail_then_counts_by_verdict(self) -> None:
        assert guardrail_findings("explain-back=violation:2,advisory:0") == ("explain-back", {"violation": 2, "advisory": 0})
        assert guardrail_findings("explain-back=") == ("explain-back", {})

    @pytest.mark.parametrize(
        "text",
        [
            "explain-back",
            "=violation:1",
            "explain-back=fault:1",
            "explain-back=violation",
            "explain-back=violation:-1",
            "explain-back=violation:1,violation:2",
        ],
    )
    def test_findings_not_in_the_form_are_refused(self, text: str) -> None:
        with pytest.raises(argparse.ArgumentTypeError):
            guardrail_findings(text)

    def test_a_guardrail_given_twice_is_refused(self, logged_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        arguments = ["--root", str(logged_engine), "new-run-log", *FINDINGS, *FINDINGS]
        assert review_main(arguments) == 2
        assert "gives standards-conformance twice" in capsys.readouterr().err

    def test_a_kernel_that_records_no_commit_is_refused(self, logged_engine: Path) -> None:
        with pytest.raises(InvalidArgument, match="records no commit"):
            write_run_log(logged_engine, None, None, {}, NOT_MEASURED, RAN_AT, read_kernel_commit=lambda: None, guardrail_findings=FOUND)
        assert not (logged_engine / "guard-log").exists()

    def test_a_measured_cost_without_cache_reads_or_time_is_refused(self, logged_engine: Path) -> None:
        empty = {**MEASURED, "totals": {**TOTALS, "cache_read_tokens": 0}, "reviewers": []}
        with pytest.raises(InvalidArgument, match="holds no cache reads, so its reviewers were not found"):
            write_run_log(logged_engine, None, None, {}, empty, RAN_AT, time=TIME, guardrail_findings=FOUND)
        with pytest.raises(InvalidArgument, match="comes with its time"):
            write_run_log(logged_engine, None, None, {}, MEASURED, RAN_AT, guardrail_findings=FOUND)
        assert not (logged_engine / "guard-log").exists()

    def test_the_command_takes_since_and_refuses_a_commit_not_under_the_head(
        self, logged_engine: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        git(logged_engine, "commit", "-q", "-am", "the change")
        reviewed_head = git(logged_engine, "rev-parse", "HEAD").strip()
        assert review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS]) == 0
        capsys.readouterr()
        assert review_main(["--root", str(logged_engine), "start-run"]) == 0
        capsys.readouterr()
        assert review_main(["--root", str(logged_engine), "new-run-log", "--since-reviewed-head", reviewed_head]) == 0
        log = written(logged_engine / capsys.readouterr().out.strip())
        assert log["reviewed_since"] == reviewed_head
        git(logged_engine, "checkout", "-q", "-b", "elsewhere", "main")
        git(logged_engine, "commit", "-q", "--allow-empty", "-m", "beside")
        elsewhere = git(logged_engine, "rev-parse", "HEAD").strip()
        git(logged_engine, "checkout", "-q", "change")
        assert review_main(["--root", str(logged_engine), "start-run"]) == 0
        assert review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS, "--since-reviewed-head", elsewhere]) == 2
        assert f"({elsewhere[:12]}) is not an ancestor of HEAD" in capsys.readouterr().err

    def test_an_unknown_mode_or_a_minted_uuid_already_named_is_refused(self, logged_engine: Path) -> None:
        with pytest.raises(InvalidArgument, match="battery-modes"):
            write_run_log(logged_engine, None, "fast", {}, NOT_MEASURED, RAN_AT, guardrail_findings=FOUND)
        write_run_log(logged_engine, None, "agentic", {}, NOT_MEASURED, RAN_AT, lambda: LOG_UUID, guardrail_findings=FOUND)
        with pytest.raises(InvalidArgument, match="already exists"):
            write_run_log(logged_engine, None, "agentic", {}, NOT_MEASURED, RAN_AT, lambda: LOG_UUID, guardrail_findings=FOUND)

    def test_two_logs_on_one_branch_in_one_minute_are_both_written(self, logged_engine: Path) -> None:
        first = write_run_log(logged_engine, None, "agentic", {}, NOT_MEASURED, RAN_AT, guardrail_findings=FOUND)
        second = write_run_log(logged_engine, None, "agentic", {}, NOT_MEASURED, RAN_AT, guardrail_findings=FOUND)
        assert first != second and all(path.name.startswith("2026-11-27-1740-change-") for path in (first, second))
        assert lint(logged_engine) == []

    def test_logs_written_at_once_in_one_minute_each_get_their_own_file(self, logged_engine: Path) -> None:
        writers = 8
        with ProcessPoolExecutor(max_workers=writers, mp_context=multiprocessing.get_context("spawn")) as pool:
            names = list(pool.map(write_log_now, [str(logged_engine)] * writers))
        assert len(set(names)) == writers and all(name.startswith("2026-11-27-1740-change-") for name in names)
        assert sorted(entry.name for entry in (logged_engine / "guard-log").iterdir() if not entry.name.startswith(".")) == sorted(names)
        assert lint(logged_engine) == []

    def test_the_command_reads_lint_counts_and_says_when_a_run_is_not_measured(
        self, logged_engine: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        arguments = ["--root", str(logged_engine), "new-run-log", *FINDINGS, "--mode", "hybrid", "--lint-finding", "RUN_LOG=1"]
        assert review_main(arguments) == 0
        captured = capsys.readouterr()
        assert "not measured: advanced.measurement.battery_costs is off" in captured.err
        log = written(logged_engine / captured.out.strip())
        assert (log["mode"], log["lint"]["findings"], log["cost"]) == ("hybrid", {"RUN_LOG": 1}, {"measured": False})

    def test_a_malformed_count_is_refused(self, logged_engine: Path) -> None:
        with pytest.raises(SystemExit):
            review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS, "--lint-finding", "RUN_LOG=0"])


class TestRunStart:
    """A run log's `ran_at` is when its run began, as `start-run` recorded it, and each run has one log."""

    def restarted(self, root: Path, started_at: datetime.datetime) -> None:
        run_start_path(root).unlink()
        record_run_start(run_start_path(root), started_at)

    def test_ran_at_is_the_recorded_start_not_the_time_of_logging(self, logged_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        for started_at, minute in ((RAN_AT + datetime.timedelta(seconds=30), "1740"), (RAN_AT + datetime.timedelta(hours=2), "1940")):
            self.restarted(logged_engine, started_at)
            assert review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS]) == 0
            path = logged_engine / capsys.readouterr().out.strip()
            assert written(path)["ran_at"] == minute_in_utc(started_at)
            assert path.name.startswith(f"2026-11-27-{minute}-change-")
            assert review_main(["--root", str(logged_engine), "start-run"]) == 0
            capsys.readouterr()
        assert lint(logged_engine) == []

    def test_start_run_records_the_time_it_ran(self, engine_repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
        git(engine_repository, "init", "-q", "-b", "a/b")
        git(engine_repository, "commit", "-q", "--allow-empty", "-m", "start")
        before = datetime.datetime.now(datetime.UTC).replace(microsecond=0)
        assert review_main(["--root", str(engine_repository), "start-run"]) == 0
        path = engine_repository / ".claude" / "guard-reports" / "a-b.run-start"
        recorded = datetime.datetime.fromisoformat(path.read_text(encoding="utf-8").strip())
        assert before <= recorded <= datetime.datetime.now(datetime.UTC)
        assert capsys.readouterr().out.strip() == f"run started at {path.read_text(encoding='utf-8').strip()}"

    def test_a_run_is_logged_once(self, logged_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS]) == 0
        capsys.readouterr()
        assert review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS]) == 2
        assert "no run was started on this branch: run `start-run`" in capsys.readouterr().err
        assert len(list((logged_engine / "guard-log").glob("*.yaml"))) == 1
        assert not run_start_path(logged_engine).exists()

    def test_a_run_never_started_is_not_logged(self, logged_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        run_start_path(logged_engine).unlink()
        assert review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS]) == 2
        assert "no run was started" in capsys.readouterr().err
        assert not (logged_engine / "guard-log").exists()

    def test_a_new_run_is_refused_while_the_last_is_unlogged(self, logged_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        recorded = run_start_path(logged_engine).read_text(encoding="utf-8")
        assert review_main(["--root", str(logged_engine), "start-run"]) == 2
        error = capsys.readouterr().err
        assert f"a run started at {recorded.strip()} has no run log yet" in error and str(run_start_path(logged_engine)) in error
        assert run_start_path(logged_engine).read_text(encoding="utf-8") == recorded

    def test_a_refused_log_keeps_the_run_open(self, logged_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS, *FINDINGS]) == 2
        assert run_start_path(logged_engine).exists()
        assert review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS]) == 0

    def test_a_start_that_is_no_time_is_refused(self, logged_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        run_start_path(logged_engine).write_text("yesterday\n", encoding="utf-8")
        assert review_main(["--root", str(logged_engine), "new-run-log", *FINDINGS]) == 2
        assert "holds no time in UTC" in capsys.readouterr().err
        assert not (logged_engine / "guard-log").exists()
