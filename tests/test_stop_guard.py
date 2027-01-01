"""engine-stop-guard: conditions, the block message, the loop guard, the crash path, its memory, and each harness's shapes."""

import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.harness.definitions import EXPERIMENT_SUBJECT_AGENT
from convergence_engine_kernel.harness.installations import CLAUDE_CODE_HOOKS, KERNEL_IN_LOCKFILE, hook_command, merged_claude_code_settings
from convergence_engine_kernel.procedures.cli import unreadable_run_repair
from convergence_engine_kernel.procedures.definitions import Procedure, ProcedureStep
from convergence_engine_kernel.procedures.operations import OpenRun, UnreadableRun, record_step, start_run
from convergence_engine_kernel.procedures.runs import OWES_BRANCH, OWES_ITEMS, OWES_REPETITION, PendingStep, ProcedureRun
from convergence_engine_kernel.stop_guard import conditions, state_store
from convergence_engine_kernel.stop_guard.adapters import (
    ClaudeCodeSubagent,
    claude_code_stop_input,
    claude_code_stop_output,
    claude_code_subagent_start_input,
    claude_code_subagent_start_output,
    claude_code_subagent_stop_input,
    outcomes_document,
    subagent_identity,
    verdict_document,
)
from convergence_engine_kernel.stop_guard.cli import main as stop_guard_main
from convergence_engine_kernel.stop_guard.conditions import (
    CONFIGURATION_SLUG,
    PROCEDURE_RUNS_SLUG,
    ConditionDeclaration,
    ask,
    ask_every_condition,
    declarations_from,
    open_procedure_steps,
    read_declarations,
    run_obligations,
    worktree_roots,
)
from convergence_engine_kernel.stop_guard.guard import stop_verdict
from convergence_engine_kernel.stop_guard.loop_guard import (
    ALLOW,
    BLOCK,
    CONSECUTIVE_BLOCK_LIMIT,
    UNCHANGED_BLOCK_LIMIT,
    GuardState,
    StopVerdict,
    decide,
)
from convergence_engine_kernel.stop_guard.obligations import (
    MESSAGE_CHARACTER_LIMIT,
    ConditionOutcome,
    Obligation,
    block_message,
    fingerprint,
    in_order,
    own_work,
    released_notice,
)
from convergence_engine_kernel.stop_guard.state_store import STATE_DIRECTORY, read_state, state_path, write_state
from tests.conftest import configuration_path, fixed_uuid

FIXTURES = Path(__file__).parent / "fixtures" / "stop_guard"
KERNEL_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_TEMPLATE = KERNEL_ROOT / "templates" / "engine-repository" / "dot-opencode" / "plugins" / "engine-stop-guard.js.tmpl"
SESSION = "session-a"
STARTED = datetime.datetime(2026, 12, 2, 16, 5, tzinfo=datetime.UTC)
OTHER_SESSION = "session-b"

RELEASE: dict[str, Any] = {
    "procedure_uuid": fixed_uuid(700, 4),
    "procedure_slug": "release",
    "title": "Release",
    "step_states": {"live": "done", "failed": "done", "not-attempted": "skipped"},
    "skip_reasons": {"member-stopped": "A member stopped the run", "precondition-unmet": "A precondition does not hold"},
    "steps": [{"step_slug": "draft"}, {"step_slug": "publish", "after": ["draft"]}],
}


def stop_guard_settings(root: Path) -> Path:
    """The engine-managed stop-guard configuration file in `root`, its directory made."""
    path = configuration_path(root, "stop-guard")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def obligation(key: str, actionable: bool = True) -> Obligation:
    return Obligation(obligation_key=key, summary=f"{key} is owed", next_action=f"close {key}", actionable=actionable)


def outcome(slug: str, *obligations: Obligation, error: str | None = None) -> ConditionOutcome:
    return ConditionOutcome(slug, tuple(obligations), error)


def repository_with_release(root: Path) -> Path:
    (root / "procedures").mkdir(parents=True)
    (root / "procedures" / "release.yaml").write_text(yaml.safe_dump(RELEASE, sort_keys=False), encoding="utf-8")
    return root


def start_release(root: Path, session_id: str = SESSION) -> str:
    return start_run(root, "release", session_id).relative_to(root).as_posix()


def engine_condition(root: Path, session_id: str) -> list[Obligation]:
    """A condition an engine declares; named by tests.test_stop_guard:engine_condition."""
    return [obligation(f"engine-{session_id}")] if (root / "owed.flag").exists() else []


not_callable = 42


class TestObligations:
    def test_actionable_obligations_come_first_in_their_conditions_order(self) -> None:
        waiting, first, second = obligation("waiting", actionable=False), obligation("first"), obligation("second")
        ordered = in_order([outcome("a", waiting, first), outcome("b", second)])
        assert ordered == [("a", first), ("b", second), ("a", waiting)]

    def test_the_fingerprint_follows_the_set_of_obligations_and_errors_not_their_order(self) -> None:
        a, b = ("c", obligation("a")), ("c", obligation("b"))
        assert fingerprint([a, b], []) == fingerprint([b, a], [])
        assert fingerprint([a, b], []) != fingerprint([a], [])
        assert fingerprint([a], []) != fingerprint([a], ["broken"])
        assert fingerprint([a], []) != fingerprint([("other", obligation("a"))], [])

    def test_the_block_message_names_every_obligation_in_order_with_how_to_close_it(self) -> None:
        listed = in_order([outcome("procedure-runs", obligation("later", actionable=False), obligation("now"))])
        message = block_message(listed, [], SESSION)
        assert message.index("1. [procedure-runs] now is owed") < message.index("2. [procedure-runs] later is owed")
        assert "Close it: close now" in message and "never" in message

    def test_the_block_message_names_a_failed_condition(self) -> None:
        message = block_message([], [("broken", "ValueError: bad")], SESSION)
        assert "`broken` failed" in message and "ValueError: bad" in message and "once per session" in message
        assert "still owes work" not in message

    def test_a_long_list_is_cut_short_and_says_how_to_see_the_rest(self) -> None:
        many = [("c", obligation(f"item-{number:04d}-" + "x" * 200)) for number in range(200)]
        message = block_message(many, [], "session-zzz")
        assert len(message) < MESSAGE_CHARACTER_LIMIT + 200
        assert "more; list them all with `uv run --frozen engine-stop-guard check --session-id session-zzz`" in message
        assert "1. [c] item-0000" in message and "item-0199" not in message

    def test_the_released_notice_names_what_is_still_owed_and_why(self) -> None:
        notice = released_notice([("c", obligation("a"))], "after 6 blocks in a row")
        assert notice.startswith("engine-stop-guard let the session stop after 6 blocks in a row") and "[c] a is owed" in notice

    def test_the_released_notice_names_what_every_session_owes_first_with_how_to_close_it(self) -> None:
        damaged = Obligation("runs/r.yaml#unreadable", "runs/r.yaml cannot be read", "repair runs/r.yaml", True, owed_by_every_session=True)
        notice = released_notice([("c", obligation("a")), ("procedure-runs", damaged)], "why")
        assert "[procedure-runs] runs/r.yaml cannot be read (close it: repair runs/r.yaml)" in notice
        assert notice.index("runs/r.yaml cannot be read") < notice.index("Still owed: [c] a is owed")
        assert "close a" not in notice  # only what every session owes carries its close step

    def test_what_every_session_owes_survives_a_long_notice_being_cut(self) -> None:
        damaged = Obligation("runs/r.yaml#unreadable", "runs/r.yaml cannot be read", "repair runs/r.yaml", True, owed_by_every_session=True)
        many = [("c", obligation("x" * 500)) for _ in range(50)]
        notice = released_notice([*many, ("procedure-runs", damaged)], "why")
        assert len(notice) == MESSAGE_CHARACTER_LIMIT and "(close it: repair runs/r.yaml)" in notice

    def test_a_long_released_notice_is_cut_to_the_limit(self) -> None:
        many = [("c", obligation("x" * 500)) for _ in range(50)]
        assert len(released_notice(many, "why")) == MESSAGE_CHARACTER_LIMIT


class TestLoopGuard:
    def owed(self, *keys: str) -> list[ConditionOutcome]:
        return [outcome("procedure-runs", *(obligation(key) for key in keys))]

    def test_nothing_owed_lets_the_session_stop_and_forgets_the_streak(self) -> None:
        verdict, state = decide([outcome("procedure-runs")], SESSION, True, GuardState("f", 3, 2, frozenset({"broken"})))
        assert verdict == StopVerdict(ALLOW, None, None, (), ())
        assert state == GuardState(reported_errors=frozenset({"broken"}))

    def test_a_stop_reached_on_its_own_is_blocked_whenever_anything_is_owed(self) -> None:
        verdict, state = decide(self.owed("a"), SESSION, False, GuardState())
        assert verdict.decision == BLOCK and verdict.reason is not None and "a is owed" in verdict.reason
        assert (state.consecutive_blocks, state.unchanged_blocks) == (1, 1)

    def test_the_same_obligations_are_blocked_on_a_bounded_number_of_times_then_released(self) -> None:
        state = GuardState()
        decisions = []
        for continuing in (False, *([True] * UNCHANGED_BLOCK_LIMIT)):
            verdict, state = decide(self.owed("a"), SESSION, continuing, state)
            decisions.append(verdict.decision)
        assert decisions == [BLOCK] * UNCHANGED_BLOCK_LIMIT + [ALLOW]
        assert verdict.notice is not None and "with nothing closed" in verdict.notice and "a is owed" in verdict.notice

    def test_an_unreadable_run_is_released_like_any_obligation_and_the_notice_says_how_to_repair_it(self, tmp_path: Path) -> None:
        (damaged,) = run_obligations(tmp_path, tmp_path, UnreadableRun("procedure-runs/r.yaml", ("empty",)))
        owed = [outcome("procedure-runs", damaged)]
        state = GuardState()
        decisions = []
        for continuing in (False, *([True] * UNCHANGED_BLOCK_LIMIT)):
            verdict, state = decide(owed, SESSION, continuing, state)
            decisions.append(verdict.decision)
        assert decisions == [BLOCK] * UNCHANGED_BLOCK_LIMIT + [ALLOW]
        assert verdict.notice is not None and "procedure-runs/r.yaml cannot be read" in verdict.notice
        assert f"(close it: {damaged.next_action})" in verdict.notice

    def test_progress_keeps_blocking_up_to_the_consecutive_limit(self) -> None:
        state = GuardState()
        decisions = []
        for number in range(CONSECUTIVE_BLOCK_LIMIT + 1):
            verdict, state = decide(self.owed(f"step-{number}"), SESSION, number > 0, state)
            decisions.append(verdict.decision)
        assert decisions == [BLOCK] * CONSECUTIVE_BLOCK_LIMIT + [ALLOW]
        assert verdict.notice is not None and f"after {CONSECUTIVE_BLOCK_LIMIT} blocks in a row" in verdict.notice

    def test_a_fresh_stop_starts_a_new_streak(self) -> None:
        exhausted = GuardState(fingerprint(in_order(self.owed("a")), []), CONSECUTIVE_BLOCK_LIMIT, UNCHANGED_BLOCK_LIMIT)
        verdict, state = decide(self.owed("a"), SESSION, False, exhausted)
        assert verdict.decision == BLOCK and (state.consecutive_blocks, state.unchanged_blocks) == (1, 1)

    def test_continuing_without_remembered_blocks_is_blocked(self) -> None:
        verdict, _ = decide(self.owed("a"), SESSION, True, GuardState())
        assert verdict.decision == BLOCK

    def test_a_failed_condition_blocks_once_then_lets_the_session_stop(self) -> None:
        failing = [outcome("procedure-runs"), outcome("broken", error="ValueError: bad")]
        first, state = decide(failing, SESSION, False, GuardState())
        assert first.decision == BLOCK and first.reason is not None and "ValueError: bad" in first.reason
        assert state.reported_errors == frozenset({"broken"})
        for continuing in (True, False):
            again, _ = decide(failing, SESSION, continuing, state)
            assert again.decision == ALLOW and again.errors == (("broken", "ValueError: bad"),) and again.notice is None

    def test_a_reported_failure_does_not_excuse_other_conditions_obligations(self) -> None:
        mixed = [*self.owed("a"), outcome("broken", error="ValueError: bad")]
        verdict, _ = decide(mixed, SESSION, False, GuardState(reported_errors=frozenset({"broken"})))
        assert verdict.decision == BLOCK and verdict.reason is not None
        assert "a is owed" in verdict.reason and "ValueError" not in verdict.reason

    def test_the_session_id_reaches_the_message(self) -> None:
        many = [outcome("c", *(obligation(f"k{number}-" + "x" * 300) for number in range(100)))]
        first, _ = decide(many, "session-one", False, GuardState())
        second, _ = decide(many, "session-two", False, GuardState())
        assert first.reason is not None and "--session-id session-one" in first.reason
        assert second.reason is not None and "--session-id session-two" in second.reason


class TestProcedureCondition:
    def open_run(self, pending: tuple[PendingStep, ...], procedure: Procedure | None, unresolved: str | None = None) -> OpenRun:
        run = ProcedureRun("procedure-runs/r.yaml", fixed_uuid(1, 7), "release", STARTED, SESSION, {})
        return OpenRun(run, pending, procedure, unresolved)

    def procedure(self) -> Procedure:
        steps = (ProcedureStep("draft"), ProcedureStep("publish", ("draft",)))
        return Procedure("release", "Release", RELEASE["step_states"], frozenset(RELEASE["skip_reasons"]), steps)

    def test_each_pending_step_is_an_obligation_with_the_commands_that_close_it(self, tmp_path: Path) -> None:
        pending = (PendingStep("draft", ()), PendingStep("publish", ("draft",)))
        draft, publish = run_obligations(tmp_path, tmp_path, self.open_run(pending, self.procedure()))
        assert draft == Obligation(
            "procedure-runs/r.yaml#draft",
            "procedure-runs/r.yaml (release): step `draft` is pending",
            "`uv run --frozen engine-procedure record procedure-runs/r.yaml draft <failed|live>` once carried out, or "
            "`uv run --frozen engine-procedure record procedure-runs/r.yaml draft <not-attempted> "
            "--reason <member-stopped|precondition-unmet>`",
            True,
        )
        assert not publish.actionable and publish.summary.endswith("; waits on draft")
        assert not draft.owed_by_every_session and not publish.owed_by_every_session

    @pytest.mark.parametrize(
        "pending, summary, action",
        [
            (
                PendingStep("route", (), OWES_BRANCH, ("approved", "rejected")),
                "step `route` owes the branch it takes",
                "`uv run --frozen engine-procedure choose procedure-runs/r.yaml route <approved|rejected>`",
            ),
            (
                PendingStep("route/approved/publish-each", (), OWES_ITEMS),
                "step `route/approved/publish-each` owes its items",
                "`uv run --frozen engine-procedure items procedure-runs/r.yaml route/approved/publish-each [<item> …]`",
            ),
            (
                PendingStep("review/2", (), OWES_REPETITION, until="The reviewers find nothing new"),
                "step `review/2` owes its next repetition",
                "begin it by recording a step inside it (`uv run --frozen engine-procedure record procedure-runs/r.yaml "
                "review/2/<step> …`), or, if the reviewers find nothing new holds, "
                "`uv run --frozen engine-procedure until procedure-runs/r.yaml review`",
            ),
            (
                PendingStep("try/2", (), OWES_REPETITION),
                "step `try/2` owes its next repetition",
                "begin it by recording a step inside it (`uv run --frozen engine-procedure record procedure-runs/r.yaml try/2/<step> …`)",
            ),
        ],
    )
    def test_a_structured_step_owes_the_command_that_moves_it_on(
        self, tmp_path: Path, pending: PendingStep, summary: str, action: str
    ) -> None:
        (found,) = run_obligations(tmp_path, tmp_path, self.open_run((pending,), self.procedure()))
        assert found.obligation_key == f"procedure-runs/r.yaml#{pending.step_path}"
        assert found.summary == f"procedure-runs/r.yaml (release): {summary}"
        assert found.next_action == action and found.actionable

    def test_a_nested_step_is_named_by_its_path(self, tmp_path: Path) -> None:
        (found,) = run_obligations(tmp_path, tmp_path, self.open_run((PendingStep("review/1/read", ("draft",)),), self.procedure()))
        assert found.obligation_key == "procedure-runs/r.yaml#review/1/read" and found.summary.endswith("; waits on draft")
        assert "record procedure-runs/r.yaml review/1/read <failed|live>" in found.next_action and not found.actionable

    def test_a_run_in_another_worktree_is_located_there(self, tmp_path: Path) -> None:
        other = tmp_path / "other"
        (found,) = run_obligations(tmp_path, other, self.open_run((PendingStep("draft", ()),), self.procedure()))
        assert found.obligation_key == f"{other}/procedure-runs/r.yaml#draft"
        assert f"`uv run --frozen engine-procedure --root {other} record procedure-runs/r.yaml draft" in found.next_action

    def test_a_run_whose_procedure_does_not_resolve_is_owed_with_the_reason(self, tmp_path: Path) -> None:
        (found,) = run_obligations(tmp_path, tmp_path, self.open_run((), None, "procedure `release` does not resolve: gone"))
        assert found.obligation_key == "procedure-runs/r.yaml#unresolved" and "does not resolve: gone" in found.summary
        assert found.actionable and "`uv run --frozen engine-lint .` names what is wrong" in found.next_action

    def test_an_unresolved_run_in_another_worktree_is_linted_there(self, tmp_path: Path) -> None:
        other = tmp_path / "other"
        (found,) = run_obligations(tmp_path, other, self.open_run((), None, "procedure `release` does not resolve: gone"))
        assert f"`uv run --frozen engine-lint {other}` names what is wrong" in found.next_action

    def test_an_unreadable_run_is_owed_with_its_problems_and_the_repair_step(self, tmp_path: Path) -> None:
        damaged = UnreadableRun("procedure-runs/r.yaml", ("does not parse: x", "missing started_at"))
        (found,) = run_obligations(tmp_path, tmp_path, damaged)
        assert found.obligation_key == "procedure-runs/r.yaml#unreadable" and found.actionable and found.owed_by_every_session
        assert (
            found.summary == "procedure-runs/r.yaml cannot be read, so it is owed by every session: does not parse: x; missing started_at"
        )
        assert found.next_action == unreadable_run_repair("procedure-runs/r.yaml")
        assert "`uv run --frozen engine-lint .`" in found.next_action and "`git log -p -- procedure-runs/r.yaml`" in found.next_action

    def test_an_unreadable_run_in_another_worktree_is_repaired_there(self, tmp_path: Path) -> None:
        other = tmp_path / "other"
        (found,) = run_obligations(tmp_path, other, UnreadableRun("procedure-runs/r.yaml", ("empty",)))
        assert found.obligation_key == f"{other}/procedure-runs/r.yaml#unreadable"
        assert f"`uv run --frozen engine-lint {other}`" in found.next_action
        assert f"`git -C {other} log -p -- procedure-runs/r.yaml`" in found.next_action

    def test_an_unreadable_run_file_is_owed_by_every_session(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path)
        start_release(root, OTHER_SESSION)
        (root / "procedure-runs" / "2026-12-03-0005-release.yaml").write_text("procedure_slug: [\n", encoding="utf-8")
        for session_id in (SESSION, OTHER_SESSION):
            keys = [item.obligation_key for item in open_procedure_steps(root, session_id)]
            assert "procedure-runs/2026-12-03-0005-release.yaml#unreadable" in keys
        verdict = stop_verdict(root, SESSION, False)
        assert verdict.decision == BLOCK and verdict.reason is not None
        assert "procedure-runs/2026-12-03-0005-release.yaml cannot be read" in verdict.reason

    def test_only_the_sessions_own_runs_count(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path)
        start_release(root, OTHER_SESSION)
        assert open_procedure_steps(root, SESSION) == []
        assert len(open_procedure_steps(root, OTHER_SESSION)) == 2

    def test_a_started_run_owes_its_pending_steps(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path)
        run_path = start_release(root)
        owed = open_procedure_steps(root, SESSION)
        assert [item.obligation_key for item in owed] == [f"{run_path}#draft", f"{run_path}#publish"]

    def test_a_directory_outside_git_is_its_own_only_worktree(self, tmp_path: Path) -> None:
        assert worktree_roots(tmp_path) == [tmp_path]

    def test_every_worktree_of_the_repository_is_asked(self, tmp_path: Path) -> None:
        main = repository_with_release(tmp_path / "main")
        git = ["git", "-C", str(main), "-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
        subprocess.run([*git, "add", "."], check=True)
        subprocess.run([*git, "commit", "-q", "-m", "procedures"], check=True)
        linked = tmp_path / "linked"
        subprocess.run([*git, "worktree", "add", "-q", str(linked), "-b", "work"], check=True)
        assert [tree.resolve() for tree in worktree_roots(main)] == [main.resolve(), linked.resolve()]
        run_path = start_release(linked)
        (draft, _) = open_procedure_steps(main, SESSION)
        assert draft.obligation_key.endswith(f"linked/{run_path}#draft") and "--root" in draft.next_action
        assert open_procedure_steps(linked, SESSION)[0].obligation_key == f"{run_path}#draft"


class TestDeclaredConditions:
    def test_a_repository_without_configuration_declares_nothing(self, tmp_path: Path) -> None:
        assert read_declarations(tmp_path) == [] and declarations_from(None) == []

    def test_declared_conditions_are_read_in_order(self) -> None:
        raw = {"conditions": [{"condition_slug": "first", "callable": "a.b:c"}, {"condition_slug": "second", "callable": "d:e"}]}
        assert declarations_from(raw) == [ConditionDeclaration("first", "a.b:c"), ConditionDeclaration("second", "d:e")]

    @pytest.mark.parametrize(
        ("raw", "names"),
        [
            ([], "a mapping"),
            ({"conditions": [], "extra": 1}, "a mapping"),
            ({"conditions": {}}, "conditions lists"),
            ({"conditions": [{"condition_slug": "a"}]}, "holds exactly"),
            ({"conditions": [{"condition_slug": "Not A Slug", "callable": "a:b"}]}, "is a slug"),
            ({"conditions": [{"condition_slug": PROCEDURE_RUNS_SLUG, "callable": "a:b"}]}, "already taken"),
            ({"conditions": [{"condition_slug": CONFIGURATION_SLUG, "callable": "a:b"}]}, "already taken"),
            ({"conditions": [{"condition_slug": "a", "callable": "a:b"}, {"condition_slug": "a", "callable": "c:d"}]}, "already taken"),
            ({"conditions": [{"condition_slug": "a", "callable": "no-colon"}]}, "package.module:function"),
            ({"conditions": [{"condition_slug": "a", "callable": "a:b:c"}]}, "package.module:function"),
        ],
    )
    def test_a_malformed_configuration_is_refused(self, raw: Any, names: str) -> None:
        with pytest.raises(MalformedRecord, match=names):
            declarations_from(raw)

    def test_a_configuration_that_does_not_parse_is_refused(self, tmp_path: Path) -> None:
        stop_guard_settings(tmp_path).write_text("conditions: [", encoding="utf-8")
        with pytest.raises(MalformedRecord, match="does not parse"):
            read_declarations(tmp_path)

    def test_a_condition_that_raises_reports_its_error(self, tmp_path: Path) -> None:
        def broken(root: Path, session_id: str) -> Sequence[Obligation]:
            raise ValueError("cannot read")

        assert ask("broken", broken, tmp_path, SESSION) == ConditionOutcome("broken", (), "ValueError: cannot read")

    def test_a_condition_that_answers_with_anything_but_obligations_reports_an_error(self, tmp_path: Path) -> None:
        def odd(root: Path, session_id: str) -> Any:
            return ["not an obligation"]

        answered = ask("odd", odd, tmp_path, SESSION)
        assert answered.error is not None and answered.error.startswith("TypeError")

    def test_a_condition_answers_with_its_obligations(self, tmp_path: Path) -> None:
        answered = ask("fine", lambda root, session_id: [obligation(session_id)], tmp_path, SESSION)
        assert answered == ConditionOutcome("fine", (obligation(SESSION),))

    def test_an_engines_conditions_are_asked_after_the_kernels(self, tmp_path: Path) -> None:
        stop_guard_settings(tmp_path).write_text(
            yaml.safe_dump({"conditions": [{"condition_slug": "engine-work", "callable": "tests.test_stop_guard:engine_condition"}]}),
            encoding="utf-8",
        )
        (tmp_path / "owed.flag").write_text("", encoding="utf-8")
        outcomes = ask_every_condition(tmp_path, SESSION)
        assert [item.condition_slug for item in outcomes] == [PROCEDURE_RUNS_SLUG, "engine-work"]
        assert outcomes[1].obligations == (obligation(f"engine-{SESSION}"),)

    @pytest.mark.parametrize(
        "callable_path", ["tests.no_such_module:condition", "tests.test_stop_guard:missing", "tests.test_stop_guard:not_callable"]
    )
    def test_a_condition_that_cannot_load_is_reported_and_the_rest_still_asked(self, tmp_path: Path, callable_path: str) -> None:
        stop_guard_settings(tmp_path).write_text(
            yaml.safe_dump({"conditions": [{"condition_slug": "unloadable", "callable": callable_path}]}), encoding="utf-8"
        )
        kernel, unloadable = ask_every_condition(tmp_path, SESSION)
        assert kernel == ConditionOutcome(PROCEDURE_RUNS_SLUG, ())
        assert unloadable.condition_slug == "unloadable" and unloadable.error is not None and callable_path in unloadable.error

    def test_a_malformed_configuration_is_reported_and_the_kernels_conditions_still_asked(self, tmp_path: Path) -> None:
        stop_guard_settings(tmp_path).write_text("unknown: 1\n", encoding="utf-8")
        kernel, configuration = ask_every_condition(tmp_path, SESSION)
        assert kernel.condition_slug == PROCEDURE_RUNS_SLUG and configuration.condition_slug == CONFIGURATION_SLUG
        assert configuration.error is not None

    def test_a_failure_inside_the_kernels_condition_is_reported(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        def failing_git(root: Path, *arguments: str) -> str:
            raise OSError("git is missing")

        (tmp_path / ".git").mkdir()
        monkeypatch.setattr(conditions, "git", failing_git)
        (kernel,) = ask_every_condition(tmp_path, SESSION)
        assert kernel.error == "OSError: git is missing"


class TestStateStore:
    def test_a_session_without_memory_starts_fresh(self, tmp_path: Path) -> None:
        assert read_state(tmp_path, SESSION) == GuardState()

    def test_state_round_trips_and_the_directory_ignores_itself(self, tmp_path: Path) -> None:
        state = GuardState("abc", 2, 1, frozenset({"b", "a"}))
        write_state(tmp_path, SESSION, state)
        assert read_state(tmp_path, SESSION) == state
        assert read_state(tmp_path, OTHER_SESSION) == GuardState()
        assert (tmp_path / STATE_DIRECTORY / ".gitignore").read_text().splitlines()[-1] == "*"

    def test_state_and_its_ignore_file_are_each_written_in_one_step(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        written: list[Path] = []

        def recording_replace(path: Path, text: str) -> None:
            written.append(path)
            replace_atomically(path, text)

        monkeypatch.setattr(state_store, "replace_atomically", recording_replace)
        write_state(tmp_path, SESSION, GuardState("abc", 1, 1))
        assert written == [tmp_path / STATE_DIRECTORY / ".gitignore", state_path(tmp_path, SESSION)]
        write_state(tmp_path, SESSION, GuardState("def", 2, 1))
        assert written[2:] == [state_path(tmp_path, SESSION)]  # the ignore file, once there, is left alone
        assert read_state(tmp_path, SESSION) == GuardState("def", 2, 1)
        assert not list((tmp_path / STATE_DIRECTORY).rglob("*.partial"))

    def test_a_session_id_never_shapes_the_path(self, tmp_path: Path) -> None:
        path = state_path(tmp_path, "../../etc/passwd")
        assert path.parent == tmp_path / STATE_DIRECTORY / "sessions" and path.name.endswith(".json") and "/" not in path.stem

    @pytest.mark.parametrize("content", ["not json", "{}", '{"last_fingerprint": 1, "consecutive_blocks": "x"}', "[]"])
    def test_unreadable_memory_starts_fresh(self, tmp_path: Path, content: str) -> None:
        path = state_path(tmp_path, SESSION)
        path.parent.mkdir(parents=True)
        path.write_text(content, encoding="utf-8")
        assert read_state(tmp_path, SESSION) == GuardState()


class TestStopVerdict:
    def test_a_session_that_owes_nothing_stops_and_leaves_no_memory(self, tmp_path: Path) -> None:
        assert stop_verdict(tmp_path, SESSION, False).decision == ALLOW
        assert not (tmp_path / STATE_DIRECTORY).exists()

    def test_the_guard_remembers_its_blocks_between_stops(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path)
        start_release(root)
        decisions = [stop_verdict(root, SESSION, continuing).decision for continuing in (False, True, True)]
        assert decisions == [BLOCK, BLOCK, ALLOW]
        assert stop_verdict(root, SESSION, False).decision == BLOCK

    def test_a_session_released_while_a_run_file_is_damaged_names_it_and_its_repair(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path)
        damaged = "procedure-runs/2026-12-03-0005-release.yaml"
        (root / damaged).parent.mkdir()
        (root / damaged).write_text("", encoding="utf-8")
        verdicts = [stop_verdict(root, SESSION, continuing) for continuing in (False, True, True)]
        assert [verdict.decision for verdict in verdicts] == [BLOCK, BLOCK, ALLOW]
        notice = verdicts[-1].notice
        assert notice is not None and f"{damaged} cannot be read" in notice
        assert "`uv run --frozen engine-lint .`" in notice and f"`git log -p -- {damaged}`" in notice

    def test_recording_every_step_lets_the_session_stop(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path)
        run_path = start_release(root)
        assert stop_verdict(root, SESSION, False).decision == BLOCK
        assert stop_guard_main(["--root", str(root), "check", "--session-id", SESSION]) == 1
        record_step(root, run_path, "draft", "live", None)
        record_step(root, run_path, "publish", "not-attempted", "precondition-unmet")
        assert stop_verdict(root, SESSION, True).decision == ALLOW


class TestClaudeCodeAdapter:
    def test_the_documented_stop_input_is_read(self) -> None:
        assert claude_code_stop_input((FIXTURES / "claude-code-stop-input.json").read_text()) == ("abc123", True)

    def test_a_missing_re_entry_flag_means_a_fresh_stop(self) -> None:
        assert claude_code_stop_input('{"session_id": "s"}') == ("s", False)

    @pytest.mark.parametrize(
        ("payload", "names"),
        [
            ("not json", "not JSON"),
            ("[]", "a JSON object"),
            ('{"stop_hook_active": false}', "no session_id"),
            ('{"session_id": "  "}', "no session_id"),
            ('{"session_id": "s", "stop_hook_active": "yes"}', "true or false"),
        ],
    )
    def test_a_malformed_input_is_refused(self, payload: str, names: str) -> None:
        with pytest.raises(Exception, match=names):
            claude_code_stop_input(payload)

    def test_a_block_is_the_documented_decision_and_reason(self) -> None:
        verdict = StopVerdict(BLOCK, "owed", None, (), ())
        assert json.loads(claude_code_stop_output(verdict) or "") == {"decision": "block", "reason": "owed"}

    def test_a_release_with_work_owed_warns_the_person(self) -> None:
        verdict = StopVerdict(ALLOW, None, "still owed", (), ())
        assert json.loads(claude_code_stop_output(verdict) or "") == {"systemMessage": "still owed"}

    def test_a_clean_stop_prints_nothing(self) -> None:
        assert claude_code_stop_output(StopVerdict(ALLOW, None, None, (), ())) is None


class TestDocuments:
    def test_the_verdict_document_is_the_harness_neutral_contract(self) -> None:
        verdict = StopVerdict(BLOCK, "why", None, (("c", obligation("a")),), (("broken", "bad"),))
        assert verdict_document(verdict) == {
            "decision": "block",
            "reason": "why",
            "notice": None,
            "obligations": [{"condition_slug": "c", "obligation_key": "a", "summary": "a is owed"}],
            "errors": [{"condition_slug": "broken", "error": "bad"}],
        }

    def test_the_outcomes_document_lists_each_conditions_answer(self) -> None:
        document = outcomes_document([outcome("c", obligation("a", actionable=False)), outcome("d", error="bad")])
        assert document["conditions"][0]["obligations"][0] == {
            "obligation_key": "a",
            "summary": "a is owed",
            "next_action": "close a",
            "actionable": False,
            "owed_by_every_session": False,
        }
        assert document["conditions"][1] == {"condition_slug": "d", "error": "bad", "obligations": []}


class TestCommand:
    def run_hook(self, root: Path, payload: str, monkeypatch: pytest.MonkeyPatch) -> int:
        monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
        return stop_guard_main(["--root", str(root), "hook", "claude-code"])

    def test_check_lists_what_is_owed_and_exits_1(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = repository_with_release(tmp_path)
        run_path = start_release(root)
        assert stop_guard_main(["--root", str(root), "check", "--session-id", SESSION]) == 1
        printed = capsys.readouterr().out
        assert f"[procedure-runs] {run_path} (release): step `draft` is pending" in printed and "close it:" in printed

    def test_check_names_a_failed_condition(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        stop_guard_settings(tmp_path).write_text("unknown: 1\n", encoding="utf-8")
        assert stop_guard_main(["--root", str(tmp_path), "check", "--session-id", SESSION]) == 1
        assert "[configuration] failed:" in capsys.readouterr().out

    def test_check_exits_0_when_nothing_is_owed_and_prints_json_on_request(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert stop_guard_main(["--root", str(tmp_path), "check", "--session-id", SESSION, "--json"]) == 0
        assert json.loads(capsys.readouterr().out) == {
            "conditions": [{"condition_slug": "procedure-runs", "error": None, "obligations": []}]
        }

    def test_decide_prints_the_verdict_and_exits_1_on_a_block(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = repository_with_release(tmp_path)
        start_release(root)
        assert stop_guard_main(["--root", str(root), "decide", "--session-id", SESSION]) == 1
        assert "still owes work" in capsys.readouterr().out

    def test_decide_reports_a_release_on_stderr(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = repository_with_release(tmp_path)
        start_release(root)
        for continuing in ([], ["--continuing"], ["--continuing"]):
            code = stop_guard_main(["--root", str(root), "decide", "--session-id", SESSION, *continuing])
        assert code == 0 and "let the session stop" in capsys.readouterr().err

    def test_decide_json_exits_0_with_the_verdict(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = repository_with_release(tmp_path)
        start_release(root)
        assert stop_guard_main(["--root", str(root), "decide", "--session-id", SESSION, "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["decision"] == "block"

    @pytest.mark.parametrize("command", ["check", "decide"])
    def test_a_bad_root_or_session_exits_2(self, tmp_path: Path, command: str, capsys: pytest.CaptureFixture[str]) -> None:
        assert stop_guard_main(["--root", str(tmp_path / "missing"), command, "--session-id", SESSION]) == 2
        assert stop_guard_main(["--root", str(tmp_path), command, "--session-id", " "]) == 2
        assert "engine-stop-guard:" in capsys.readouterr().err

    def test_the_claude_code_hook_blocks_with_the_documented_json(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = repository_with_release(tmp_path)
        start_release(root)
        assert self.run_hook(root, json.dumps({"session_id": SESSION, "stop_hook_active": False}), monkeypatch) == 0
        printed = json.loads(capsys.readouterr().out)
        assert printed["decision"] == "block" and "draft" in printed["reason"]

    def test_the_claude_code_hook_is_silent_when_nothing_is_owed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert self.run_hook(tmp_path, (FIXTURES / "claude-code-stop-input.json").read_text(), monkeypatch) == 0
        assert capsys.readouterr().out == ""

    def test_the_claude_code_hook_never_exits_2(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        # Exit 2 would block the stop with stderr as the reason; a broken hook must let the session stop instead.
        assert self.run_hook(tmp_path, "not json", monkeypatch) == 1
        assert "engine-stop-guard: InvalidArgument" in capsys.readouterr().err

    def test_a_guard_that_fails_lets_the_session_stop_and_says_why(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        def failing_verdict(root: Path, session_id: str, continuing: bool) -> StopVerdict:
            raise RuntimeError("disk full")

        monkeypatch.setattr("convergence_engine_kernel.stop_guard.cli.stop_verdict", failing_verdict)
        assert self.run_hook(tmp_path, '{"session_id": "s"}', monkeypatch) == 1
        captured = capsys.readouterr()
        assert captured.out == "" and "RuntimeError: disk full" in captured.err


class TestSubagents:
    """A subagent is held only to the procedure runs it started, under its own identity, with the same bounds."""

    IDENTITY = subagent_identity(SESSION, "agent-1")

    def damage(self, root: Path) -> None:
        damaged = root / "procedure-runs" / "2026-12-05-0001-release.yaml"
        damaged.parent.mkdir(exist_ok=True)
        damaged.write_text("", encoding="utf-8")

    def test_own_work_drops_what_every_session_owes_and_failed_conditions(self) -> None:
        shared = Obligation("d#unreadable", "d cannot be read", "repair d", True, owed_by_every_session=True)
        mine = obligation("mine")
        assert own_work([outcome("procedure-runs", shared, mine), outcome("engine", error="bad")]) == [
            outcome("procedure-runs", mine),
            outcome("engine"),
        ]

    def test_the_identity_joins_the_session_and_the_agent(self) -> None:
        assert self.IDENTITY == "session-a/agent/agent-1" and subagent_identity(SESSION, "agent-2") != self.IDENTITY

    def test_a_subagent_is_held_to_its_own_run_within_the_same_bounds(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path)
        start_release(root, self.IDENTITY)
        decisions = [stop_verdict(root, self.IDENTITY, continuing, subagent=True).decision for continuing in (False, True, True)]
        assert decisions == [BLOCK] * UNCHANGED_BLOCK_LIMIT + [ALLOW]

    def test_a_subagent_is_not_held_to_its_sessions_runs_nor_the_session_to_its(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path)
        start_release(root, SESSION)
        assert stop_verdict(root, self.IDENTITY, False, subagent=True).decision == ALLOW
        root_two = repository_with_release(tmp_path / "two")
        start_release(root_two, self.IDENTITY)
        assert stop_verdict(root_two, SESSION, False).decision == ALLOW

    def test_a_damaged_run_file_holds_the_session_never_a_subagent(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path)
        self.damage(root)
        assert stop_verdict(root, self.IDENTITY, False, subagent=True).decision == ALLOW
        assert stop_verdict(root, SESSION, False).decision == BLOCK

    def test_a_failed_condition_never_holds_a_subagent(self, tmp_path: Path) -> None:
        stop_guard_settings(tmp_path).write_text("unknown: 1\n", encoding="utf-8")
        assert stop_verdict(tmp_path, self.IDENTITY, False, subagent=True).decision == ALLOW
        assert stop_verdict(tmp_path, SESSION, False).decision == BLOCK

    def test_the_documented_subagent_inputs_are_read(self) -> None:
        stop = (FIXTURES / "claude-code-subagent-stop-input.json").read_text()
        assert claude_code_subagent_stop_input(stop) == (ClaudeCodeSubagent("abc123/agent/def456", "Explore"), False)
        start = (FIXTURES / "claude-code-subagent-start-input.json").read_text()
        assert claude_code_subagent_start_input(start) == ClaudeCodeSubagent("abc123/agent/agent-abc123", "Explore")

    @pytest.mark.parametrize(
        ("agent_type", "is_subject"),
        [
            (EXPERIMENT_SUBJECT_AGENT, True),
            ("workflow-subagent", False),  # a workflow's agent started without an agent type
            ("general-purpose", False),
            ("consideration-runner", False),
            ("", False),  # Claude Code's own internal agents
            (None, False),  # an input from before agent_type
            ("Experiment-Subject", False),
            ("plugin:experiment-subject", False),
        ],
    )
    def test_only_the_experiment_subject_definition_is_a_subject(self, agent_type: str | None, is_subject: bool) -> None:
        payload: dict[str, Any] = {"session_id": SESSION, "agent_id": "agent-1"}
        payload |= {} if agent_type is None else {"agent_type": agent_type}
        assert claude_code_subagent_start_input(json.dumps(payload)).is_experiment_subject is is_subject
        assert claude_code_subagent_stop_input(json.dumps(payload))[0].is_experiment_subject is is_subject

    @pytest.mark.parametrize("agent_type", [7, None, ["experiment-subject"]])
    def test_an_agent_type_that_is_not_a_string_is_refused(self, agent_type: Any) -> None:
        payload = json.dumps({"session_id": SESSION, "agent_id": "agent-1", "agent_type": agent_type})
        with pytest.raises(InvalidArgument, match="agent_type is a string"):
            claude_code_subagent_start_input(payload)
        with pytest.raises(InvalidArgument, match="agent_type is a string"):
            claude_code_subagent_stop_input(payload)

    @pytest.mark.parametrize(
        "payload",
        ['{"session_id": "s"}', '{"agent_id": "a"}', '{"session_id": "s", "agent_id": "a\\nb"}', "[]"],
    )
    def test_a_subagent_input_without_both_identities_is_refused(self, payload: str) -> None:
        with pytest.raises(Exception, match=r"no agent_id|no session_id|a JSON object"):
            claude_code_subagent_stop_input(payload)
        with pytest.raises(Exception, match=r"no agent_id|no session_id|a JSON object"):
            claude_code_subagent_start_input(payload)

    def test_a_subagent_is_told_its_identity_as_it_starts(self) -> None:
        output = json.loads(claude_code_subagent_start_output(self.IDENTITY))
        assert output["hookSpecificOutput"]["hookEventName"] == "SubagentStart"
        context = output["hookSpecificOutput"]["additionalContext"]
        assert f"--session-id {self.IDENTITY}`" in context and "$CLAUDE_CODE_SESSION_ID" in context

    def run_hook(self, root: Path, hook: str, payload: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> int:
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
        return stop_guard_main(["--root", str(root), "hook", hook])

    def test_the_subagent_hooks_tell_the_identity_then_hold_to_it(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = repository_with_release(tmp_path)
        self.damage(root)
        payload = {"session_id": SESSION, "agent_id": "agent-1"}
        assert self.run_hook(root, "claude-code-subagent-start", payload, monkeypatch) == 0
        assert self.IDENTITY in capsys.readouterr().out
        assert self.run_hook(root, "claude-code-subagent-stop", payload, monkeypatch) == 0
        assert capsys.readouterr().out == ""  # only a damaged file is owed, which a subagent is never held to
        start_release(root, self.IDENTITY)
        assert self.run_hook(root, "claude-code-subagent-stop", payload | {"stop_hook_active": False}, monkeypatch) == 0
        assert json.loads(capsys.readouterr().out)["decision"] == "block"

    @pytest.mark.parametrize("agent_type", ["workflow-subagent", "general-purpose", ""])
    def test_every_other_subagent_is_still_told_its_identity_and_held(
        self, agent_type: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = repository_with_release(tmp_path)
        payload = {"session_id": SESSION, "agent_id": "agent-1", "agent_type": agent_type}
        assert self.run_hook(root, "claude-code-subagent-start", payload, monkeypatch) == 0
        context = json.loads(capsys.readouterr().out)["hookSpecificOutput"]["additionalContext"]
        assert f"--session-id {self.IDENTITY}`" in context
        start_release(root, self.IDENTITY)
        assert self.run_hook(root, "claude-code-subagent-stop", payload | {"stop_hook_active": False}, monkeypatch) == 0
        assert json.loads(capsys.readouterr().out)["decision"] == "block"

    def test_an_experiment_subject_is_neither_told_of_procedure_runs_nor_held(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root = repository_with_release(tmp_path)
        payload = {"session_id": SESSION, "agent_id": "agent-1", "agent_type": EXPERIMENT_SUBJECT_AGENT}
        assert self.run_hook(root, "claude-code-subagent-start", payload, monkeypatch) == 0
        assert capsys.readouterr() == ("", "")  # no additional context at all
        start_release(root, self.IDENTITY)  # even a run under its own identity does not hold it
        for continuing in (False, True, True):
            stopping = payload | {"stop_hook_active": continuing}
            assert self.run_hook(root, "claude-code-subagent-stop", stopping, monkeypatch) == 0
            assert capsys.readouterr() == ("", "")
        assert not (root / ".engine-stop-guard").exists()  # the guard was never asked, so it remembers nothing

    def test_decide_holds_a_subagent_only_to_its_own_work(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        root = repository_with_release(tmp_path)
        self.damage(root)
        assert stop_guard_main(["--root", str(root), "decide", "--session-id", "child", "--subagent", "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["decision"] == "allow"
        assert stop_guard_main(["--root", str(root), "decide", "--session-id", "child"]) == 1


class TestDocumentedCommands:
    def test_every_command_the_guide_tells_a_reader_to_run_is_runnable_as_written(self) -> None:
        # Each tool's own syntax lives in pattern:stop-guard-commands; in the guideline a backticked `engine-… ARG` is an instruction to
        # run it, which works only through the repository's uv environment.
        guide = (KERNEL_ROOT / "guidelines" / "stop-guard.md").read_text(encoding="utf-8")
        prose = [line for line in guide.splitlines() if not line.startswith("|")]
        bare = [span for line in prose for span in re.findall(r"`([^`]+)`", line) if re.match(r"engine-[a-z-]+ ", span)]
        assert bare == []
        assert "`uv run --frozen engine-procedure start PROCEDURE --session-id ID`" in guide


def name_the_kernel_in_the_lockfile(root: Path) -> None:
    (root / "uv.lock").write_text(f"version = 1\n\n[[package]]\n{KERNEL_IN_LOCKFILE}\n", encoding="utf-8")


class TestAdapterTemplates:
    def test_the_claude_code_settings_run_the_hook_from_the_project(self, engine_repository: Path) -> None:
        settings = json.loads((engine_repository / ".claude" / "settings.json").read_text())
        (handler,) = settings["hooks"]["Stop"][0]["hooks"]
        assert handler["type"] == "command" and "matcher" not in settings["hooks"]["Stop"][0]
        assert handler["command"] == hook_command(next(each for each in CLAUDE_CODE_HOOKS if each.event == "Stop"))
        assert "uv run --quiet --frozen engine-stop-guard hook claude-code 2>&1" in handler["command"]
        assert settings == merged_claude_code_settings({})  # what engine-harness install writes

    def test_the_opencode_plugin_is_the_kernels_template(self, engine_repository: Path) -> None:
        emitted = (engine_repository / ".opencode" / "plugins" / "engine-stop-guard.js").read_text()
        assert emitted == PLUGIN_TEMPLATE.read_text()

    def run_plugin(self, tmp_path: Path, root: Path, steps: list[Any], uv_body: str | None = None) -> tuple[dict[str, Any], list[str], str]:
        """The plugin, run by a stand-in for OpenCode; what it did, each uv call it made, and its stderr. `uv_body`
        replaces what the stand-in for uv does after recording its arguments."""
        plugin = tmp_path / "plugin.mjs"
        shutil.copyfile(PLUGIN_TEMPLATE, plugin)
        # A stand-in for uv that records its arguments and runs this checkout's tool (`uv run --quiet --frozen TOOL …`).
        bin_directory = tmp_path / "bin"
        bin_directory.mkdir()
        calls = tmp_path / "uv-calls.txt"
        fake_uv = bin_directory / "uv"
        runs_this_checkout = (
            'tool="$4"\nshift 4\n'
            'case "$tool" in engine-harness) module=harness ;; *) module=stop_guard ;; esac\n'
            f'exec "{sys.executable}" -m "convergence_engine_kernel.$module.cli" "$@"\n'
        )
        fake_uv.write_text(f'#!/bin/sh\necho "$*" >> "{calls}"\n{uv_body or runs_this_checkout}', encoding="utf-8")
        fake_uv.chmod(0o755)
        steps_file = tmp_path / "steps.json"
        steps_file.write_text(json.dumps(steps), encoding="utf-8")
        environment = os.environ | {"PATH": f"{bin_directory}{os.pathsep}{os.environ['PATH']}", "PYTHONPATH": str(KERNEL_ROOT / "src")}
        completed = subprocess.run(
            ["node", str(FIXTURES / "opencode-plugin-harness.mjs"), str(plugin), str(root), str(steps_file)],
            capture_output=True,
            text=True,
            check=True,
            env=environment,
            timeout=120,
        )
        seen = json.loads(completed.stdout.strip().splitlines()[-1])
        return seen, calls.read_text().splitlines() if calls.exists() else [], completed.stderr

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_the_opencode_plugin_sends_the_session_back_while_it_owes_work(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path / "repository")
        name_the_kernel_in_the_lockfile(root)
        start_release(root)
        idle = {"idle": {"sessionID": SESSION, "background": []}}
        steps = [idle, idle, idle, {"idle": {"sessionID": OTHER_SESSION, "background": []}}, {"person_prompt": SESSION}, idle]
        seen, calls, stderr = self.run_plugin(tmp_path, root, steps)
        assert seen["id"] == "engine-stop-guard" and seen["hooks"] == ["prompt", "experimental.idle"]
        assert [message["sessionID"] for message in seen["synthetic"]] == [SESSION] * (UNCHANGED_BLOCK_LIMIT + 1)
        assert all("step `draft` is pending" in message["text"] for message in seen["synthetic"])
        assert all(message["metadata"] == {"source": "engine-stop-guard"} for message in seen["synthetic"])
        continuing = ["--continuing" in line for line in calls if " decide " in line]
        assert continuing == [False, True, True, False, False]
        assert "let the session stop" in stderr

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_the_opencode_plugin_installs_what_opencode_needs_as_it_loads(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path / "repository")
        name_the_kernel_in_the_lockfile(root)
        _, calls, _ = self.run_plugin(tmp_path, root, [])
        assert calls == ["run --quiet --frozen engine-harness install --harness opencode --quiet"]
        assert (root / ".opencode" / "plugins" / "engine-stop-guard.js").read_text() == PLUGIN_TEMPLATE.read_text()

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_outside_an_engine_repository_the_opencode_plugin_does_nothing(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path / "repository")
        start_release(root)
        seen, calls, _ = self.run_plugin(tmp_path, root, [{"idle": {"sessionID": SESSION, "background": []}}])
        assert seen["hooks"] == [] and seen["synthetic"] == [] and calls == []

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_with_a_kernel_that_predates_the_guard_the_opencode_plugin_lets_every_session_stop_silently(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path / "repository")
        name_the_kernel_in_the_lockfile(root)
        start_release(root)
        missing = 'echo "error: Failed to spawn: $4" >&2\nexit 2\n'
        seen, calls, stderr = self.run_plugin(tmp_path, root, [{"idle": {"sessionID": SESSION, "background": []}}], missing)
        assert seen["synthetic"] == [] and len(calls) == 2 and "engine-stop-guard" not in stderr

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_the_opencode_plugin_holds_a_subagent_only_to_its_own_work(self, tmp_path: Path) -> None:
        root = repository_with_release(tmp_path / "repository")
        name_the_kernel_in_the_lockfile(root)
        start_release(root, "child")
        (root / "procedure-runs" / "damaged.yaml").write_text(":\n", encoding="utf-8")  # owed by every session
        steps = [
            {"child": {"sessionID": "child", "parentID": SESSION}},
            {"child": {"sessionID": "idle-child", "parentID": SESSION}},
            {"idle": {"sessionID": "child", "background": []}},
            {"idle": {"sessionID": "idle-child", "background": []}},
            {"idle": {"sessionID": SESSION, "background": []}},
        ]
        seen, calls, _ = self.run_plugin(tmp_path, root, steps)
        decided = [line for line in calls if " decide " in line]
        assert ["--subagent" in line for line in decided] == [True, True, False]
        held = [(message["sessionID"], "damaged.yaml" in message["text"]) for message in seen["synthetic"]]
        assert held == [("child", False), (SESSION, True)]  # the subagent's own run, never the damaged file

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_compaction_keeps_the_session_continuing(self, tmp_path: Path) -> None:
        # OpenCode compacts a session in place: its ID is kept and no prompt hook runs, so a block before and a stop after
        # are one continuation, and the plugin needs no compaction hook.
        root = repository_with_release(tmp_path / "repository")
        name_the_kernel_in_the_lockfile(root)
        start_release(root)
        idle = {"idle": {"sessionID": SESSION, "background": []}}
        seen, calls, _ = self.run_plugin(tmp_path, root, [idle, {"compaction": SESSION}, idle])
        assert "compaction" not in seen["hooks"] and seen["compactions"] == 1
        assert ["--continuing" in line for line in calls if " decide " in line] == [False, True]
