"""Backfilling a run logged before schema version 2: cost and time beside its log, never in it."""

import datetime
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.lint.checks import check_run_log_backfill
from convergence_engine_kernel.review import backfill, costs
from convergence_engine_kernel.review.cli import main as review_main
from tests.conftest import fixed_uuid, lint
from tests.test_review import git
from tests.test_review_costs import TestAgentRuns, assistant, bash
from tests.test_run_log import MEASURED, RAN_AT, TIME, version_one

RAN = ("explain-back", "privacy-and-forbidden-names", "reference-integrity", "reference-semantics")
LOG_UUID = fixed_uuid(1, 7)
NAME = f"2026-11-27-1740-kernel-review-checks-{LOG_UUID}.yaml"


class TestLegacyGuardrail:
    @pytest.mark.parametrize(
        "description, guardrail",
        [
            ("guard:reference-integrity", "reference-integrity"),
            ("Guard: reference-semantics", "reference-semantics"),
            ("#8 guard reference-integrity", "reference-integrity"),
            ("explain-back blind reader A", "explain-back"),
            ("Blind reader B kernel #3", "explain-back"),
            ("guard privacy review", "privacy-and-forbidden-names"),
            ("guard-reference-semantics kernel #3", "reference-semantics"),
            ("guard-privacy #6 rerun", "privacy-and-forbidden-names"),
            ("guard reference review", None),  # two guardrails start with `reference`
            ("Re-check touched guardrails", None),
            ("guard:token-efficiency", None),  # did not run
            ("privacy notes", None),  # a first word alone, without `guard`
        ],
    )
    def test_an_untagged_reviewer_is_known_by_a_guardrail_that_ran(self, description: str, guardrail: str | None) -> None:
        assert backfill.legacy_guardrail(RAN)({"description": description}) == guardrail


def write_log(root: Path, name: str, **changes: Any) -> Path:
    path = root / "guard-log" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(version_one(**changes), sort_keys=False))
    return path


class TestWindow:
    def test_reviewers_start_after_the_branchs_previous_log_within_the_limit(self, tmp_path: Path) -> None:
        earlier = RAN_AT - datetime.timedelta(hours=2)
        write_log(tmp_path, f"2026-11-27-1540-kernel-review-checks-{fixed_uuid(2, 7)}.yaml", run_log_uuid=fixed_uuid(2, 7), ran_at=earlier)
        other_branch = RAN_AT - datetime.timedelta(hours=1)
        write_log(
            tmp_path, f"2026-11-27-1640-other-{fixed_uuid(3, 7)}.yaml", run_log_uuid=fixed_uuid(3, 7), ran_at=other_branch, branch="other"
        )
        logged = backfill.read_run_log(write_log(tmp_path, NAME))
        assert backfill.window_start(tmp_path / "guard-log", logged, datetime.timedelta(hours=6)) == earlier
        assert backfill.window_start(tmp_path / "guard-log", logged, datetime.timedelta(hours=1)) == RAN_AT - datetime.timedelta(hours=1)


class TestWrite:
    def test_it_writes_beside_the_log_and_never_twice(self, tmp_path: Path) -> None:
        logged = backfill.read_run_log(write_log(tmp_path, NAME))
        path = backfill.write_backfill(tmp_path, logged, MEASURED, TIME, datetime.date(2026, 12, 16), lambda: fixed_uuid(9, 7))
        assert path == tmp_path / "guard-log" / "backfills" / NAME
        record = yaml.safe_load(path.read_text())
        assert (record["backfills_run_log_uuid"], record["backfilled"], record["cost"]) == (LOG_UUID, True, MEASURED)
        assert check_run_log_backfill(f"guard-log/backfills/{NAME}", record, {NAME: LOG_UUID}) == []
        with pytest.raises(InvalidArgument, match="backfilled once"):
            backfill.write_backfill(tmp_path, logged, MEASURED, TIME, datetime.date(2026, 12, 16))

    def test_a_version_two_log_or_no_reviewer_is_refused(self, tmp_path: Path) -> None:
        current = backfill.read_run_log(write_log(tmp_path, NAME, record_schema_version=2))
        with pytest.raises(InvalidArgument, match="already records its cost"):
            backfill.write_backfill(tmp_path, current, MEASURED, TIME, datetime.date(2026, 12, 16))
        logged = backfill.read_run_log(write_log(tmp_path, NAME))
        with pytest.raises(InvalidArgument, match="no reviewer"):
            backfill.write_backfill(tmp_path, logged, costs.run_log_cost([], None), TIME, datetime.date(2026, 12, 16))
        with pytest.raises(InvalidArgument, match="not a run log"):
            backfill.read_run_log(write_log(tmp_path, "broken.yaml", guardrails="none"))


class TestLint:
    @pytest.mark.parametrize(
        "changes, message",
        [
            ({"run_log_backfill_uuid": fixed_uuid(9, 4)}, "version 7 UUID"),
            ({"record_schema_version": 2}, "record_schema_version is 1"),
            ({"backfills_run_log_uuid": fixed_uuid(5, 7)}, "named as the run log it adds to"),
            ({"backfilled": False}, "backfilled is true"),
            ({"backfilled_on": "today"}, "backfilled_on is a date"),
            ({"cost": {"measured": False}}, "cost is a measured cost"),
            ({"cost": {**MEASURED, "reviewers": []}}, "lists each reviewer"),
            ({"time": {}}, "time holds exactly"),
        ],
    )
    def test_each_breach_is_reported(self, changes: dict[str, Any], message: str, tmp_path: Path) -> None:
        record = yaml.safe_load(
            backfill.render_backfill(
                fixed_uuid(9, 7), backfill.read_run_log(write_log(tmp_path, NAME)), MEASURED, TIME, datetime.date(2026, 12, 16)
            )
        )
        record.update(changes)
        findings = check_run_log_backfill(f"guard-log/backfills/{NAME}", record, {NAME: LOG_UUID})
        assert any(message in finding.message for finding in findings), findings

    def test_the_shape_is_a_mapping_in_order(self) -> None:
        assert "YAML mapping" in check_run_log_backfill("p", [], {})[0].message
        assert "holds exactly" in check_run_log_backfill("p", {"cost": {}}, {})[0].message


class TestCommand:
    def test_it_backfills_a_logged_run_from_the_session_and_lint_reads_it(
        self, engine_repository: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        log_name = f"2026-12-09-1001-kernel-review-checks-{LOG_UUID}.yaml"
        ran_at = datetime.datetime(2026, 12, 9, 10, 1, tzinfo=datetime.UTC)
        write_log(engine_repository, log_name, ran_at=ran_at, guardrails={"ran": list(RAN), "not_applicable": []})
        git(engine_repository, "init", "-q", "-b", "main")
        harness = tmp_path / "harness"
        session = costs.project_directory(harness, engine_repository) / "s1"
        (session.parent).mkdir(parents=True)
        (session.parent / "s1.jsonl").write_text("")
        removed_worktree = "/w/kernel/.claude/worktrees/gone"
        reading = [assistant(0, "r1", [bash("t1", f"cat {removed_worktree}/README.md")])]
        TestAgentRuns().write(session, "a", {"agentType": "general-purpose", "description": "guard reference-integrity review"}, reading)
        TestAgentRuns().write(session, "b", {"agentType": "general-purpose", "description": "helper"}, reading)
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(harness))
        log_arguments = ["--root", str(engine_repository), "backfill-run-log", str(engine_repository / "guard-log" / log_name)]
        assert review_main([*log_arguments, "--session", "s1", "--reviewed-root", removed_worktree]) == 0
        assert "nothing is backfilled" in capsys.readouterr().err  # measurement is off by default
        assert not (engine_repository / "guard-log" / "backfills").exists()
        (engine_repository / "group-configuration.yaml").write_text("advanced:\n  measurement:\n    battery_costs: true\n")
        (engine_repository / "workspace.yaml").write_text(
            "workspace_uuid: 00000000-0000-4000-8000-000000000077\nworkspace_slug: group\nworkspace_name: Group\n"
        )
        git(engine_repository, "add", "group-configuration.yaml", "workspace.yaml")
        git(engine_repository, "commit", "-q", "-m", "measure")
        arguments = [
            "--root",
            str(engine_repository),
            "backfill-run-log",
            str(engine_repository / "guard-log" / log_name),
            "--session",
            "s1",
        ]
        assert review_main([*arguments, "--reviewed-root", removed_worktree]) == 0
        out = capsys.readouterr().out
        assert out.strip() == f"guard-log/backfills/{log_name}\t1 reviewer(s)"
        written = yaml.safe_load((engine_repository / "guard-log" / "backfills" / log_name).read_text())
        assert [entry["guardrail"] for entry in written["cost"]["reviewers"]] == ["reference-integrity"]
        assert "/w/kernel" not in (engine_repository / "guard-log" / "backfills" / log_name).read_text()
        assert lint(engine_repository) == []
        assert review_main([*arguments]) == 2  # nothing of this repository's own root in the transcripts
