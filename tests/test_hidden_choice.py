"""guardrail:hidden-choice: when a Change's signature holds it or runs it without blocking, its hybrid guardrail, and its fixtures."""

import datetime
import json
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.lint.checks import check_record
from convergence_engine_kernel.record_kinds import LocatedRecord, kernel_kinds
from convergence_engine_kernel.review import battery, cli
from convergence_engine_kernel.review.config import config_from_mappings
from convergence_engine_kernel.review.context import review_context
from convergence_engine_kernel.review.diff import FileChange
from convergence_engine_kernel.review.fixtures import (
    FixtureOutcome,
    GuardrailFixture,
    answer_file_name,
    fixture_prompt,
    hit_rate,
    load_fixture,
    load_fixtures,
    parsed_verdict,
    render_outcomes,
    scored_answers,
    task_file_name,
)
from convergence_engine_kernel.review.guardrails import Guardrail, available_guardrails, parse_guardrail
from convergence_engine_kernel.review.hybrid.closed_questions import ClosedQuestionRequest, ClosedQuestionResult, YesNoAnswer
from convergence_engine_kernel.review.hybrid.findings import AnsweredProbe
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailContext, kernel_hybrid_guardrails
from convergence_engine_kernel.review.hybrid.hidden_choice import NO_DESCRIPTION, HiddenChoiceGuardrail
from convergence_engine_kernel.review.reviewers import AGENTS_DIRECTORY
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet, Selection, select_guardrails
from convergence_engine_kernel.review.session_agents import launch_prompt
from convergence_engine_kernel.review.sign_off import OWNERS_REVIEW_SETTINGS, SignOffRequirement
from convergence_engine_kernel.vocabularies import kernel_vocabularies
from tests.test_lint import VERSIONS
from tests.test_review import KERNEL_ROOT, OPUS, base_config, begin_change, git, write_review_settings

FIXTURES = KERNEL_ROOT / "tests" / "fixtures" / "guardrails" / "hidden-choice"
HELD = Guardrail("hidden-choice", "Hidden Choice", "checklist", "Q?", "kernel", unsigned_changes_only=True)
OTHER = Guardrail("token-efficiency", "Token Efficiency", "checklist", "Q?", "kernel")


def change_set(*paths: str) -> ChangeSet:
    files = tuple(ChangedFile(FileChange(path, None, "modified", ((3, "new"),), ((3, "old"),)), None, None) for path in paths)
    return ChangeSet("main", "a" * 40, "WORKTREE", files, ())


TRIAL = {"started_on": datetime.date(2026, 12, 1), "ends_on": datetime.date(2026, 12, 30)}
DURING, AFTER = datetime.date(2026, 12, 30), datetime.date(2026, 12, 31)


def requirement(sign_off: str) -> SignOffRequirement:
    return SignOffRequirement(sign_off, "README.md", OWNERS_REVIEW_SETTINGS)


class TestSignOff:
    def selection(
        self, sign_off: str, signed: bool = False, today: datetime.date = DURING, trial: dict[str, datetime.date] | None = None
    ) -> Selection:
        overrides: dict[str, Any] = {"guardrails": {"hidden-choice": ["all"], "token-efficiency": ["all"]}}
        if trial is not None:
            overrides["signing_trial"] = trial
        config = config_from_mappings(base_config(**overrides), (), frozenset({"agentic"}))
        change = replace(change_set("README.md"), sign_off=requirement(sign_off), signed=signed)
        return select_guardrails(change, config, {"hidden-choice": HELD, "token-efficiency": OTHER}, today=today)

    @staticmethod
    def outcome(selection: Selection) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
        return tuple(selection.selected), selection.not_applicable, selection.held_by_sign_off, selection.not_blocking

    def test_a_change_nobody_must_sign_is_reviewed_and_gated(self) -> None:
        assert self.outcome(self.selection("none")) == (("hidden-choice", "token-efficiency"), (), (), ())

    def test_a_change_nobody_must_sign_is_gated_during_a_trial_too(self) -> None:
        assert self.outcome(self.selection("none", trial=TRIAL)) == (("hidden-choice", "token-efficiency"), (), (), ())

    def test_a_change_a_member_signs_is_reviewed_without_blocking_during_a_trial(self) -> None:
        expected = (("hidden-choice", "token-efficiency"), (), (), ("hidden-choice",))
        assert self.outcome(self.selection("person", trial=TRIAL)) == expected
        assert self.outcome(self.selection("none", signed=True, today=TRIAL["started_on"], trial=TRIAL)) == expected

    def test_a_change_a_member_signs_is_skipped_outside_a_trial(self) -> None:
        held = (("token-efficiency",), ("hidden-choice",), ("hidden-choice",), ())
        assert self.outcome(self.selection("person")) == held
        assert self.outcome(self.selection("none", signed=True)) == held
        assert self.outcome(self.selection("person", today=AFTER, trial=TRIAL)) == held
        before = TRIAL["started_on"] - datetime.timedelta(days=1)
        assert self.outcome(self.selection("person", today=before, trial=TRIAL)) == held

    def test_a_change_with_paths_whose_own_setting_needs_no_signature_is_reviewed_and_gated(self) -> None:
        config = config_from_mappings(base_config(guardrails={"hidden-choice": ["all"]}), (), frozenset({"agentic"}))
        mixed = SignOffRequirement("person", "src/a.py", OWNERS_REVIEW_SETTINGS, ("src/a.py",), ("notes/b.md",))
        change = replace(change_set("README.md"), sign_off=mixed)
        assert select_guardrails(change, config, {"hidden-choice": HELD}, today=DURING).selected.keys() == {"hidden-choice"}
        signed = replace(change, signed=True)
        assert not select_guardrails(signed, config, {"hidden-choice": HELD}, today=DURING).selected

    def test_a_signature_carried_where_none_is_required_counts(self) -> None:
        assert self.outcome(self.selection("none", signed=True)) != self.outcome(self.selection("none", signed=False))

    def test_the_default_requirement_is_a_members_signature(self) -> None:
        assert change_set("README.md").sign_off.required and not change_set("README.md").signed

    def test_a_guardrail_without_the_flag_is_never_held_or_unblocked(self) -> None:
        for selection in (self.selection("person", signed=True), self.selection("person", signed=True, trial=TRIAL)):
            assert "token-efficiency" in selection.selected and "token-efficiency" not in selection.not_blocking

    def test_a_held_guardrail_off_its_surfaces_stays_not_applicable(self) -> None:
        config = config_from_mappings(
            base_config(surfaces={"code": ["src/**"]}, guardrails={"hidden-choice": ["code"]}, signing_trial=TRIAL), ()
        )
        change = replace(change_set("README.md"), signed=True)
        selection = select_guardrails(change, config, {"hidden-choice": HELD}, today=DURING)
        assert self.outcome(selection) == ((), ("hidden-choice",), (), ())

    def test_the_kernels_record_carries_the_flag(self) -> None:
        kernel = available_guardrails(KERNEL_ROOT, KERNEL_ROOT)
        assert kernel["hidden-choice"].unsigned_changes_only and not kernel["explain-back"].unsigned_changes_only
        text = (KERNEL_ROOT / "guardrails" / "hidden-choice.md").read_text()
        assert parse_guardrail("hidden-choice.md", text, "kernel").review_pass == "checklist"

    def test_lint_accepts_only_true(self) -> None:
        located = LocatedRecord(kernel_kinds()["guardrail"], "hidden-choice")
        text = (KERNEL_ROOT / "guardrails" / "hidden-choice.md").read_text()
        assert check_record("guardrails/hidden-choice.md", located, text, kernel_vocabularies(), VERSIONS, check_title=True).findings == []
        broken = text.replace("unsigned_changes_only: true", "unsigned_changes_only: false")
        findings = check_record("guardrails/hidden-choice.md", located, broken, kernel_vocabularies(), VERSIONS, check_title=True).findings
        assert [finding.check_id for finding in findings] == ["FIELD_VALUE"]

    def test_scope_marks_a_guardrail_run_beside_a_signature(
        self, choice_engine: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        write_review_settings(choice_engine, {**choice_config(), "signing_trial": TRIAL})
        git(choice_engine, "add", "-A")  # the trial's new configuration file is the change under review
        monkeypatch.setattr(datetime, "date", FixedDate)
        assert cli.main(["--root", str(choice_engine), "scope"]) == 0
        run = [line for line in capsys.readouterr().out.splitlines() if line.startswith("run\thidden-choice")]
        assert run and run[0].endswith("recorded, not blocking: beside a member's signature during the signing trial")


class FixedDate(datetime.date):
    @classmethod
    def today(cls) -> FixedDate:
        return cls(DURING.year, DURING.month, DURING.day)


class TestSigningTrial:
    def test_it_is_read_with_both_days_included(self) -> None:
        trial = config_from_mappings(base_config(signing_trial=TRIAL), ()).signing_trial
        assert trial is not None and trial.is_active_on(TRIAL["started_on"]) and trial.is_active_on(DURING)
        assert not trial.is_active_on(AFTER) and config_from_mappings(base_config(), ()).signing_trial is None

    @pytest.mark.parametrize(
        "trial, message",
        [
            ({"started_on": TRIAL["started_on"]}, "exactly started_on and ends_on"),
            ({**TRIAL, "days": 30}, "exactly started_on and ends_on"),
            ({**TRIAL, "ends_on": "2026-12-30"}, "are dates"),
            ({**TRIAL, "started_on": datetime.datetime(2026, 12, 1, 9, 0)}, "are dates"),
            ({**TRIAL, "ends_on": datetime.date(2026, 11, 30)}, "before started_on"),
            ("30 days", "must be a mapping"),
        ],
    )
    def test_a_malformed_trial_is_refused(self, trial: Any, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            config_from_mappings(base_config(signing_trial=trial), ())

    def test_the_context_names_held_and_unblocked_guardrails(self) -> None:
        signed = TestSignOff().selection("person", trial=TRIAL)
        text = review_context(change_set("README.md"), {}, signed, [], 0, ["No findings."])
        assert "never block: hidden-choice." in text and "held because" not in text
        held = TestSignOff().selection("person")
        assert "outside a signing trial: hidden-choice." in review_context(change_set("README.md"), {}, held, [], 0, ["No findings."])

    def test_the_context_names_the_requirement_and_the_file_that_set_it(self) -> None:
        change = replace(change_set("docs/a.md"), sign_off=SignOffRequirement("none", "docs/a.md", f"docs/{OWNERS_REVIEW_SETTINGS}"))
        text = review_context(change, {}, TestSignOff().selection("none"), [], 0, ["No findings."])
        assert f"Sign-off: none (set by docs/{OWNERS_REVIEW_SETTINGS} for docs/a.md)." in text


class TestHybridGuardrail:
    def test_one_question_per_covered_file_with_the_description(self) -> None:
        plan = HiddenChoiceGuardrail().plan(change_set("a.py", "b.md", "c.md"), GuardrailContext(frozenset({"a.py", "b.md"}), "Do X."))
        assert [subject.state["file"] for subject in plan.subjects] == ["a.py", "b.md"]
        state = plan.subjects[0].state
        assert (state["description_of_what_was_asked"], state["removed_lines"], state["added_lines"]) == ("Do X.", "old", "new")
        assert plan.subjects[0].probes[0].location.line == 3 and plan.findings == []

    def test_each_question_reads_the_assumptions_the_change_records(self) -> None:
        recorded = ChangedFile(
            FileChange("assumptions/2026/12/2026-12-08-a-limit.md", None, "added", ((1, "# A limit of ten"),), ()), None, None
        )
        code = ChangedFile(FileChange("a.py", None, "modified", ((3, "LIMIT = 10"),), ()), None, None)
        plan = HiddenChoiceGuardrail().plan(
            ChangeSet("main", "a", "WORKTREE", (code, recorded), ()), GuardrailContext(frozenset({"a.py"}), "Do X.")
        )
        assert plan.subjects[0].state["assumptions_recorded_in_this_change"] == "# A limit of ten"
        unrecorded = HiddenChoiceGuardrail().plan(change_set("a.py"), GuardrailContext(frozenset({"a.py"}), "Do X."))
        assert unrecorded.subjects[0].state["assumptions_recorded_in_this_change"] == "(none)"

    def test_a_missing_description_and_a_pure_deletion_are_stated(self) -> None:
        deleted = ChangeSet("main", "a", "WORKTREE", (ChangedFile(FileChange("a.md", None, "deleted", (), ((1, "x"),)), "x", None),), ())
        subject = HiddenChoiceGuardrail().plan(deleted, GuardrailContext(frozenset({"a.md"}), None)).subjects[0]
        assert subject.state["description_of_what_was_asked"] == NO_DESCRIPTION and subject.state["added_lines"] == "(none)"
        assert subject.probes[0].location.line is None

    def test_a_confident_yes_is_an_escalation_and_doubt_goes_to_the_agent(self) -> None:
        probes = (
            HiddenChoiceGuardrail().plan(change_set("a.py", "b.py", "c.py"), GuardrailContext(frozenset({"a.py", "b.py", "c.py"}))).subjects
        )
        answers = [AnsweredProbe(s.probes[0], YesNoAnswer(p)) for s, p in zip(probes, (0.95, 0.05, 0.5), strict=True)]
        out = HiddenChoiceGuardrail().conclude(answers, 0.8, change_set())
        assert [(f.location.path, f.verdict) for f in out.findings] == [("a.py", "escalation")]
        assert [item.location.path for item in out.review] == ["c.py"]

    def test_it_is_among_the_kernels_checks(self) -> None:
        assert list(kernel_hybrid_guardrails()) == ["hidden-choice", "external-claims", "standard-form"]


class TestFixtures:
    def test_the_kernels_fixtures_load_with_both_answers(self) -> None:
        fixtures = load_fixtures(FIXTURES)
        assert len(fixtures) == 10 and sum(f.expects_finding for f in fixtures) == 5
        assert all(f.diff.startswith("diff --git ") and f.description and f.note for f in fixtures)

    def test_a_malformed_fixture_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(MalformedRecord, match="not a directory"):
            load_fixtures(tmp_path / "none")
        with pytest.raises(MalformedRecord, match="no fixtures"):
            load_fixtures(tmp_path)
        case = tmp_path / "case"
        case.mkdir()
        (case / "description.md").write_text("d")
        with pytest.raises(MalformedRecord, match=r"lacks change\.diff, expected\.yaml"):
            load_fixture(case)
        (case / "change.diff").write_text("diff --git a/x b/x\n")
        (case / "expected.yaml").write_text("expects_finding: maybe\nnote: n\n")
        with pytest.raises(MalformedRecord, match="expects_finding"):
            load_fixture(case)

    def test_the_prompt_carries_the_description_and_the_diff(self) -> None:
        fixture = load_fixture(FIXTURES / "fixes-typos")
        prompt = fixture_prompt(fixture)
        assert "Fix spelling" in prompt and "+The battery is expensive" in prompt and "VERDICT: finding" in prompt

    @pytest.mark.parametrize(
        "answer, verdict",
        [
            ("1. escalation …\n\nVERDICT: finding", True),
            ("No findings.\nVERDICT: none", False),
            ("VERDICT: none\nverdict: FINDING", True),
            ("No findings.", None),
        ],
    )
    def test_the_last_verdict_line_decides(self, answer: str, verdict: bool | None) -> None:
        assert parsed_verdict(answer) is verdict

    def test_the_hit_rate_counts_each_kind_of_outcome(self) -> None:
        outcomes = [
            FixtureOutcome("tp", True, True, ""),
            FixtureOutcome("fn", True, False, ""),
            FixtureOutcome("fp", False, True, ""),
            FixtureOutcome("tn", False, False, ""),
            FixtureOutcome("nv", True, None, ""),
        ]
        rate = hit_rate(outcomes)
        assert (rate.total, rate.correct, rate.no_verdict) == (5, 2, 1)
        assert (rate.true_positives, rate.false_negatives, rate.false_positives, rate.true_negatives) == (1, 1, 1, 1)
        assert rate.render() == "hit rate 2/5; found 1 of 2 that hide one; false alarms 1 of 2 that do not; no verdict 1"
        report = render_outcomes("hidden-choice", "agentic", outcomes)
        assert "| nv | finding | no verdict | no |" in report and "| tn | none | none | yes |" in report


def choice_config() -> dict[str, Any]:
    return base_config(
        surfaces={"guidance": ["README.md"]},
        guardrails={"hidden-choice": ["all"], "explain-back": ["all"]},
        agent_models={"default": OPUS, "by_agent": {"guard-explain-back-reader-a": "claude-haiku-5-5"}},
        closed_questions={"model": "judge-1", "input_price_per_million_tokens": "0"},
    )


@pytest.fixture
def choice_engine(engine_repository: Path) -> Path:
    write_review_settings(engine_repository, choice_config())
    git(engine_repository, "init", "-q", "-b", "main")
    battery.write_reviewer_files(engine_repository)
    git(engine_repository, "add", "-A")
    git(engine_repository, "commit", "-q", "-m", "start")
    begin_change(engine_repository)
    return engine_repository


class TestRunFixtures:
    @staticmethod
    def answer(fixture: GuardrailFixture) -> str:
        return "1. escalation\n\nVERDICT: finding" if "MAX_ATTEMPTS" in fixture_prompt(fixture) else "No findings.\nVERDICT: none"

    def test_the_reviewer_is_the_selected_checklist_guardrails_agent(self, choice_engine: Path) -> None:
        assert battery.fixture_reviewer(choice_engine, "hidden-choice") == "guard-hidden-choice"

    def test_saved_answers_are_scored_by_their_verdicts(self, tmp_path: Path) -> None:
        fixtures = load_fixtures(FIXTURES)
        for fixture in fixtures:
            (tmp_path / answer_file_name(fixture)).write_text(self.answer(fixture))
        outcomes = scored_answers(fixtures, tmp_path)
        assert [o.name for o in outcomes if o.found] == ["drops-failed-events"]
        assert hit_rate(outcomes).correct == 6 and outcomes[0].detail == self.answer(fixtures[0])

    def test_a_missing_answer_stops_the_scoring_naming_each(self, tmp_path: Path) -> None:
        fixtures = load_fixtures(FIXTURES)
        (tmp_path / answer_file_name(fixtures[0])).write_text("VERDICT: none")
        with pytest.raises(MalformedRecord, match="no answer for") as refused:
            scored_answers(fixtures, tmp_path)
        assert fixtures[0].name not in str(refused.value) and all(f.name in str(refused.value) for f in fixtures[1:])

    def test_a_fixture_task_holds_its_description_and_diff_and_bars_other_files(self) -> None:
        fixture = load_fixtures(FIXTURES)[0]
        task = fixture_prompt(fixture)
        assert fixture.description in task and fixture.diff in task and "read no other file" in task
        assert "expects_finding" not in task and fixture.note not in task

    def test_a_guardrail_without_a_checklist_reviewer_is_refused(self, choice_engine: Path) -> None:
        with pytest.raises(MalformedRecord, match="not a selected checklist"):
            battery.fixture_reviewer(choice_engine, "explain-back")

    def test_a_reviewer_without_a_definition_is_refused(self, choice_engine: Path) -> None:
        (choice_engine / AGENTS_DIRECTORY / "guard-hidden-choice.md").unlink()
        with pytest.raises(MalformedRecord, match="no agent definition for guard-hidden-choice"):
            battery.fixture_reviewer(choice_engine, "hidden-choice")

    def test_the_hybrid_check_runs_each_fixture(self, choice_engine: Path) -> None:
        client = ScriptedClient()
        result = battery.run_fixtures_hybrid(choice_engine, "hidden-choice", load_fixtures(FIXTURES), client_factory=lambda *_: client)
        found = {o.name: o.found for o in result.outcomes}
        assert found["drops-failed-events"] is True and found["fixes-typos"] is False and found["renames-per-convention"] is None
        assert len(result.hybrid) == 10

    def test_a_guardrail_without_a_hybrid_check_is_refused(self, choice_engine: Path) -> None:
        with pytest.raises(InvalidArgument, match="no hybrid guardrail"):
            battery.run_fixtures_hybrid(choice_engine, "explain-back", load_fixtures(FIXTURES), client_factory=lambda *_: ScriptedClient())

    def test_the_command_writes_tasks_then_scores_the_saved_answers(self, choice_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        arguments = ["--root", str(choice_engine), "run-fixtures", "--guardrail", "hidden-choice", "--fixtures", str(FIXTURES)]
        assert cli.main(arguments) == 0
        lines = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
        fixtures = load_fixtures(FIXTURES)
        launches, follow_up = lines[:-1], lines[-1]
        assert [line[:2] for line in launches] == [["launch", "guard-hidden-choice"]] * len(fixtures)
        directory = Path(follow_up[1].rpartition("--answers ")[2])
        assert follow_up[0] == "then" and f"--fixtures {FIXTURES}" in follow_up[1]
        for fixture, line in zip(fixtures, launches, strict=True):
            task = directory / task_file_name(fixture)
            assert line[2] == launch_prompt(task) and task.read_text() == fixture_prompt(fixture)
            assert line[3] == str(directory / answer_file_name(fixture))
            Path(line[3]).write_text(self.answer(fixture))
        assert cli.main([*arguments, "--answers", str(directory)]) == 0
        out = capsys.readouterr().out.splitlines()
        assert out[0] == "hit rate 6/10; found 1 of 5 that hide one; false alarms 0 of 5 that do not; no verdict 0"
        assert Path(out[1]).name.endswith("hidden-choice.fixtures.agentic.md")

    def test_scoring_before_every_answer_is_saved_fails(self, choice_engine: Path, tmp_path: Path) -> None:
        arguments = ["--root", str(choice_engine), "run-fixtures", "--guardrail", "hidden-choice", "--fixtures", str(FIXTURES)]
        assert cli.main([*arguments, "--answers", str(tmp_path)]) == 2


@dataclass
class ScriptedClient:
    """Yes for the dropped-events change, unsure for the rename, no otherwise."""

    model: str = "judge-1"
    requests: list[ClosedQuestionRequest] = field(default_factory=list)

    def answer(self, request: ClosedQuestionRequest) -> ClosedQuestionResult:
        self.requests.append(request)
        state = json.dumps(request.state)
        probability = 0.95 if "MAX_ATTEMPTS" in state else 0.5 if "read_review_config" in state else 0.05
        return ClosedQuestionResult(self.model, {key: YesNoAnswer(probability) for key in request.questions}, 1, 1, 0.1, False)
