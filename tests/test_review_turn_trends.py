"""Turns across runs: each guardrail against the others and all together, beside its cost and fixes; and by class per run."""

from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.review.turn_trends import read_run_turns, render_turns_by_guardrail, run_turns

NAME = "2026-12-09-1304-kernel-facets-01a25ae7-906b-74e6-b063-fe423e6abbb2.yaml"
KERNEL = "c" * 40


def reviewer(guardrail: str, model: str = "opus", cache_reads: int = 1000, **turns: int) -> dict[str, Any]:
    by_class = {name.replace("_", "-"): {"turns": count, "in_a_row": 0} for name, count in turns.items()}
    return {"guardrail": guardrail, "model": model, "cache_read_tokens": cache_reads, "turns_by_class": by_class}


def log(
    *reviewers: dict[str, Any], catches: tuple[str, ...] = (), findings: dict[str, dict[str, int]] | None = None, **cost: Any
) -> dict[str, Any]:
    return {
        "kernel_commit": KERNEL,
        "guardrails": {"ran": [entry.get("guardrail") for entry in reviewers]} | ({"findings": findings} if findings else {}),
        "catches": [{"by": by, "class": "violation", "note": "n"} for by in catches],
        "cost": {"measured": True, "reviewers": list(reviewers), **cost},
    }


class TestRunTurns:
    def test_a_log_gives_its_turns_its_fixes_and_the_commit_that_classed_them(self) -> None:
        run = run_turns(NAME, log(reviewer("a", read_change=2), catches=("a", "a", "LINT_CHECK")), None, "kernel")
        assert run is not None
        assert (run.run, run.domain, run.classed_at_kernel_commit) == ("2026-12-09-1304-kernel-facets", "kernel", KERNEL)
        assert run.reviewers[0].turns_by_class == {"read-change": 2}
        assert run.fixes_by_guardrail == {"a": 2, "LINT_CHECK": 1}

    def test_a_backfill_gives_the_turns_a_version_one_log_lacks(self) -> None:
        old = {"catches": [{"by": "a", "class": "advisory", "note": "n"}]}
        backfill = {"backfilled_at_kernel_commit": "d" * 40, "cost": {"measured": True, "reviewers": [reviewer("a", search=1)]}}
        run = run_turns(NAME, old, backfill, "kernel")
        assert run is not None and (run.classed_at_kernel_commit, run.fixes_by_guardrail) == ("d" * 40, {"a": 1})

    def test_findings_come_from_the_log_else_its_backfill_else_none(self) -> None:
        counted = {"a": {"violation": 1, "advisory": 2}}
        run = run_turns(NAME, log(reviewer("a", search=1), findings=counted), {"findings": {"a": {"violation": 9}}}, "kernel")
        assert run is not None and run.findings_by_guardrail == counted
        backfill = {"cost": {"reviewers": [reviewer("a", search=1)]}, "findings": {"a": {"advisory": 4}}}
        from_backfill = run_turns(NAME, {"catches": []}, backfill, "kernel")
        assert from_backfill is not None and from_backfill.findings_by_guardrail == {"a": {"advisory": 4}}
        uncounted = run_turns(NAME, log(reviewer("a", search=1)), None, "kernel")
        assert uncounted is not None and uncounted.findings_by_guardrail is None

    def test_a_run_without_turns_is_left_out(self) -> None:
        assert run_turns(NAME, {"cost": {"measured": False}}, None, "kernel") is None
        assert run_turns(NAME, log({"guardrail": "a"}), {"cost": "none"}, "kernel") is None


class TestRender:
    def test_guardrails_against_each_other_and_together_then_classes_per_run(self) -> None:
        first = run_turns(
            NAME,
            log(
                reviewer("a", read_change=3, list_change=1, cache_reads=4000),
                reviewer("b", model="haiku", report=1, cache_reads=1000),
                catches=("a", "a"),
                findings={"a": {"violation": 1, "escalation": 0, "pending-approval": 0, "advisory": 1}, "b": {"advisory": 1}},
            ),
            None,
            "kernel",
        )
        second = run_turns(NAME.replace("1304", "1404"), log(reviewer("a", search=2), domain="design"), None, "kernel")
        assert first is not None and second is not None
        text = render_turns_by_guardrail([first, second])
        assert "| kernel | a | opus (1) | 1 | 1 | 4 | 4.0 | 4,000 | 2 (1/0/0/1) | 2.0 | 2 | 2.0 |" in text
        assert "| kernel | b | haiku (1) | 1 | 1 | 1 | 1.0 | 1,000 | 1 (0/0/0/1) | 1.0 | 0 | - |" in text
        assert "| kernel | **all guardrails** | haiku (1), opus (1) | 1 | 2 | 5 | 2.5 | 2,500 | 3 (1/0/0/2) | 1.7 | 2 | 2.5 |" in text
        assert "| design | a | opus (1) | 1 | 1 | 2 | 2.0 | 1,000 | - | - | 0 | - |" in text  # no findings recorded
        assert f"| 2026-12-09-1304-kernel-facets | kernel | {KERNEL} | 2 | 2.5 | 2.0 |" in text
        assert text.index("| kernel | a |") < text.index("| kernel | b |")  # most turns first

    def test_turns_per_finding_count_only_the_runs_that_recorded_findings(self) -> None:
        counted = run_turns(NAME, log(reviewer("a", search=4), findings={"a": {"violation": 2}}), None, "kernel")
        uncounted = run_turns(NAME.replace("1304", "1404"), log(reviewer("a", search=10)), None, "kernel")
        assert counted is not None and uncounted is not None
        assert "| kernel | a | opus (2) | 2 | 2 | 14 | 7.0 | 1,000 | 2 (2/0/0/0) | 2.0 | 0 | - |" in render_turns_by_guardrail(
            [counted, uncounted]
        )

    def test_no_run_with_turns_says_so(self) -> None:
        assert render_turns_by_guardrail([]) == "No run recorded turns by class.\n"


def test_logs_and_backfills_are_read_from_each_repository(tmp_path: Path) -> None:
    (tmp_path / "guard-log" / "backfills").mkdir(parents=True)
    (tmp_path / "guard-log" / NAME).write_text(yaml.safe_dump({"catches": []}))
    backfill = {"backfilled_at_kernel_commit": KERNEL, "cost": {"reviewers": [reviewer("a", report=1)]}}
    (tmp_path / "guard-log" / "backfills" / NAME).write_text(yaml.safe_dump(backfill))
    (tmp_path / "guard-log" / NAME.replace("1304", "1305")).write_text("{unclosed")
    (runs,) = read_run_turns([tmp_path])
    assert runs.reviewers[0].guardrail == "a"
