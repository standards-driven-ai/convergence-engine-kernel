"""engine-review's hybrid mode: closed questions, its gates, the hybrid run, its report, comparisons and evaluations."""

import datetime
import functools
import json
import subprocess
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from convergence_engine_kernel.errors import InvalidArgument, MalformedRecord
from convergence_engine_kernel.grants.workspaces import WorkspaceRecords
from convergence_engine_kernel.ratification_marks import RatificationMark
from convergence_engine_kernel.review import battery, cli
from convergence_engine_kernel.review.config import ClosedQuestionSettings, committed_disclosure_settings
from convergence_engine_kernel.review.diff import FileChange
from convergence_engine_kernel.review.hybrid import compare, evaluation, realizations, typesafe
from convergence_engine_kernel.review.hybrid.closed_questions import (
    ChoiceAnswer,
    ChoiceQuestion,
    ClosedQuestionError,
    ClosedQuestionRequest,
    ClosedQuestionResult,
    DisclosureRefused,
    RequestTooLarge,
    RetryPolicy,
    TransientClosedQuestionError,
    YesNoAnswer,
    YesNoQuestion,
    call_with_retries,
)
from convergence_engine_kernel.review.hybrid.disclosure import (
    DisclosureGate,
    carries_personal_detail,
    normalized,
    sending_refusal,
    sent_strings,
)
from convergence_engine_kernel.review.hybrid.findings import (
    AnsweredProbe,
    Finding,
    Location,
    Outcome,
    Probe,
    ReviewItem,
    Unsettled,
    averaged,
    decided_option,
    interpret,
    reversed_options,
)
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailContext, GuardrailOutput, conclude_each, covered_files, quoted
from convergence_engine_kernel.review.hybrid.report import run_json, run_markdown
from convergence_engine_kernel.review.hybrid.run import WITHHELD_REASON, HybridRun, RequestRecord, run_hybrid
from convergence_engine_kernel.review.hybrid.subjects import Subject, merge_subjects, split_subject
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet
from tests.conftest import add_configuration, configuration_path, fixed_uuid
from tests.test_grants import grant_text, member_text
from tests.test_review import OPUS, SECRET_NAME, base_config, begin_change, commit_on_main, git, write_review_settings
from tests.test_review_session_agents import PERMISSION

YES_NO = YesNoQuestion("Is it so?")
PASS_OR_FLAG = {"true": Outcome("violation", "fix it"), "false": Outcome(None)}
CLOSED_QUESTIONS = ClosedQuestionSettings("judge-1", Decimal("0.5"), 0.8, 2, 2)


def probe(item: str = "x", guardrail: str = "g", outcomes: Mapping[str, Outcome] | None = None, line: int = 1) -> Probe:
    return Probe(guardrail, "c", Location("a.md", line), item, YES_NO, PASS_OR_FLAG if outcomes is None else outcomes)


class TestClosedQuestions:
    def test_transient_failures_are_retried_with_backoff(self) -> None:
        slept: list[float] = []
        calls: Iterator[str | Exception] = iter([TransientClosedQuestionError("busy"), TransientClosedQuestionError("busy"), "ok"])

        def call() -> str:
            outcome = next(calls)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        assert call_with_retries(call, RetryPolicy(4, 0.5, slept.append)) == "ok" and slept == [0.5, 1.0]

    def test_the_last_transient_failure_and_any_other_error_propagate(self) -> None:
        def busy() -> str:
            raise TransientClosedQuestionError("busy")

        def broken() -> str:
            raise ClosedQuestionError("bad")

        with pytest.raises(TransientClosedQuestionError):
            call_with_retries(busy, RetryPolicy(2, 0.1, lambda _: None))
        slept: list[float] = []
        with pytest.raises(ClosedQuestionError, match="bad"):
            call_with_retries(broken, RetryPolicy(3, 0.1, slept.append))
        assert slept == []


def response(answers: dict[str, Any], input_tokens: int = 100) -> bytes:
    return json.dumps({"model": "jev-1", "answers": answers, "usage": {"input_tokens": input_tokens, "output_tokens": 3}}).encode()


class TestTypeSafe:
    REQUEST = ClosedQuestionRequest(
        {"file": "a"}, {"q0": YES_NO, "q1": ChoiceQuestion("Which?", {"a": "first", "b": {"covers": "second"}})}
    )

    def client(self, status: int, body: bytes, seen: list[Any] | None = None) -> typesafe.TypeSafeClient:
        def transport(url: str, payload: bytes, headers: Mapping[str, str], timeout: float) -> tuple[int, bytes]:
            if seen is not None:
                seen.append((url, json.loads(payload), dict(headers)))
            return status, body

        ticks = iter([1.0, 3.5])
        return typesafe.TypeSafeClient("key", "jev-1", transport=transport, clock=lambda: next(ticks))

    def test_a_request_is_sent_and_its_answers_parsed(self) -> None:
        seen: list[Any] = []
        body = response(
            {
                "q0": {"type": "noul", "noul": 0.9},
                "q1": {"type": "choice", "choice": "a", "confidence": 0.7, "probabilities": {"a": 0.7, "b": 0.3}},
            }
        )
        result = self.client(200, body, seen).answer(self.REQUEST)
        url, payload, headers = seen[0]
        assert url == typesafe.ENDPOINT and headers["Authorization"] == "Bearer key" and typesafe.LONG_CONTEXT_HEADER not in headers
        assert payload["questions"]["q0"] == {"type": "noul", "instructions": "Is it so?"}
        assert payload["questions"]["q1"]["criteria"] == {"a": "first", "b": {"covers": "second"}}
        assert result.answers == {"q0": YesNoAnswer(0.9), "q1": ChoiceAnswer("a", 0.7, {"a": 0.7, "b": 0.3})}
        assert (result.input_tokens, result.output_tokens, result.seconds, result.long_context) == (100, 3, 2.5, False)

    def test_yes_no_criteria_are_sent_only_when_given(self) -> None:
        assert typesafe.question_payload(YesNoQuestion("Q", true="yes when")) == {
            "type": "noul",
            "instructions": "Q",
            "criteria": {"true": "yes when"},
        }

    @pytest.mark.parametrize(
        "status, error", [(429, TransientClosedQuestionError), (503, TransientClosedQuestionError), (400, ClosedQuestionError)]
    )
    def test_an_error_status_is_raised_by_kind(self, status: int, error: type[Exception]) -> None:
        with pytest.raises(error):
            self.client(status, b"no").answer(self.REQUEST)

    def test_a_response_missing_an_answer_or_of_an_unknown_type_is_refused(self) -> None:
        with pytest.raises(ClosedQuestionError, match="lacks answers for q1"):
            self.client(200, response({"q0": {"type": "noul", "noul": 0.1}})).answer(self.REQUEST)
        with pytest.raises(ClosedQuestionError, match="unexpected answer type"):
            typesafe.parse_answer({"type": "essay"})

    def test_long_context_is_flagged_or_refused_by_size(self) -> None:
        assert typesafe.LONG_CONTEXT_HEADER in typesafe.request_headers("k", typesafe.STANDARD_SAFE_TOKENS + 1, True)
        with pytest.raises(RequestTooLarge, match="not allowed"):
            typesafe.request_headers("k", typesafe.STANDARD_SAFE_TOKENS + 1, False)
        with pytest.raises(RequestTooLarge, match="exceeds"):
            typesafe.request_headers("k", typesafe.LONG_CONTEXT_TOKENS + 1, True)

    def test_only_its_own_models_are_served(self) -> None:
        assert typesafe.serves("jev-1.14.0") and not typesafe.serves("judge-1")


class TestRealizations:
    def test_the_key_comes_from_the_environment_else_the_env_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv(typesafe.API_KEY_VARIABLE, raising=False)
        (tmp_path / ".env").write_text(f"# keys\nexport {typesafe.API_KEY_VARIABLE}='from-file'\nOTHER=x\n")
        client = realizations.closed_question_client(tmp_path, "jev-1")
        assert isinstance(client, typesafe.TypeSafeClient) and client.api_key == "from-file"
        monkeypatch.setenv(typesafe.API_KEY_VARIABLE, "from-env")
        assert realizations.api_key(tmp_path, typesafe.API_KEY_VARIABLE) == "from-env"

    def test_a_missing_key_or_an_unserved_model_is_refused(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv(typesafe.API_KEY_VARIABLE, raising=False)
        with pytest.raises(MalformedRecord, match="set JEV_API_KEY"):
            realizations.closed_question_client(tmp_path, "jev-1")
        with pytest.raises(MalformedRecord, match="no realization"):
            realizations.closed_question_client(tmp_path, "judge-1")


class TestDisclosure:
    MARK = RatificationMark(
        fixed_uuid(70, 4), "permit-workspace-content", None, datetime.date(2026, 11, 27), "https://example.invalid/review/1"
    )

    def test_framework_content_may_be_sent(self) -> None:
        assert sending_refusal(DisclosureGate("b" * 40, True, None, ())) is None

    def test_a_workspace_is_sent_only_with_its_owners_permission(self) -> None:
        refusal = sending_refusal(DisclosureGate("b" * 40, False, None, ()))
        assert refusal is not None and "repository.workspace_content_permitted" in refusal and "bbbbbbbbbbbb" in refusal
        assert sending_refusal(DisclosureGate("b" * 40, False, self.MARK, ())) is None

    def test_the_committed_settings_are_read_alone(self) -> None:
        settings = committed_disclosure_settings(
            {"closed_questions": {"workspace_content_permitted_by": PERMISSION}, "forbidden_strings": ["Zoë"], "other": 1}
        )
        assert settings.workspace_content_permitted_by is not None and [f.text for f in settings.forbidden_strings] == ["Zoë"]
        assert (
            committed_disclosure_settings(None)
            == committed_disclosure_settings({})
            == committed_disclosure_settings({"closed_questions": None})
        )
        assert committed_disclosure_settings(None).workspace_content_permitted_by is None

    @pytest.mark.parametrize(
        "raw, message",
        [
            ("text", "must be a mapping"),
            ({"closed_questions": ["x"]}, "closed_questions must be a mapping"),
            ({"closed_questions": {"workspace_content_permitted_by": {**PERMISSION, "capability": "x"}}}, "permit-workspace-content"),
            ({"forbidden_strings": [""]}, "non-empty string"),
        ],
    )
    def test_committed_settings_that_do_not_parse_are_refused(self, raw: Any, message: str) -> None:
        with pytest.raises(MalformedRecord, match=message):
            committed_disclosure_settings(raw)

    def test_a_personal_detail_is_found_whatever_its_case(self) -> None:
        assert carries_personal_detail([f"written by {SECRET_NAME.upper()}"], [SECRET_NAME])
        assert not carries_personal_detail(["written by nobody"], [SECRET_NAME])

    def test_a_detail_is_matched_within_one_sent_string_not_across_two(self) -> None:
        assert carries_personal_detail(["x", "by Zoë Ångström"], ["zoë ångström"])
        assert not carries_personal_detail(["Zoë", "Ångström"], ["Zoë Ångström"])
        assert not carries_personal_detail([], ["Zoë"]) and not carries_personal_detail(["Zoë"], [])

    def test_normalizing_composes_folds_and_collapses_whitespace(self) -> None:
        assert normalized(" Zoe\u0308\n\tÅNGSTRÖM\u00a0 ") == "zoë ångström"
        assert normalized("Straße") == "strasse" and normalized('a\\b "c"') == 'a\\b "c"'

    def test_every_string_a_request_sends_is_checked(self) -> None:
        request = ClosedQuestionRequest(
            {"key one": ["item", {"nested": 7}], "none": None},
            {
                "q0": ChoiceQuestion("choose", {"a": "first", "b": {"covers": "second", "not_for": "third"}}),
                "q1": YesNoQuestion("yes or no", "when yes", {"covers": "when no"}),
                "q2": YesNoQuestion("bare"),
            },
        )
        assert list(sent_strings(request)) == [
            "key one", "item", "nested", "7", "none",
            "q0", "choose", "a", "first", "b", "covers", "second", "not_for", "third",
            "q1", "yes or no", "when yes", "covers", "when no",
            "q2", "bare",
        ]  # fmt: skip
        assert list(sent_strings(ClosedQuestionRequest("a state as text", {}))) == ["a state as text"]


class TestFindings:
    def test_a_yes_no_answer_settles_either_way_or_not_at_all(self) -> None:
        assert decided_option(YesNoAnswer(0.9), 0.8) == ("true", 0.9)
        assert decided_option(YesNoAnswer(0.1), 0.8)[0] == "false"
        assert decided_option(YesNoAnswer(0.6), 0.8) == (None, 0.6)

    def test_options_sharing_an_outcome_pool_their_probability(self) -> None:
        passing = Outcome(None)
        outcomes = {"a": passing, "b": passing, "c": Outcome("violation")}
        answer = ChoiceAnswer("c", 0.4, {"a": 0.35, "b": 0.25, "c": 0.4})
        option, confidence = decided_option(answer, 0.6, outcomes)
        assert option == "a" and confidence == pytest.approx(0.6)
        assert decided_option(answer, 0.8, outcomes)[0] is None
        assert decided_option(answer, 0.4) == ("c", 0.4) and decided_option(answer, 0.5)[0] is None

    def test_an_answer_becomes_a_finding_a_pass_or_an_item_for_the_agent(self) -> None:
        assert interpret(AnsweredProbe(probe(), YesNoAnswer(0.95)), 0.8) == Finding(
            "g", "c", Location("a.md", 1), "violation", "fix it", "x", 0.95
        )
        assert interpret(AnsweredProbe(probe(), YesNoAnswer(0.05)), 0.8) is None
        assert isinstance(interpret(AnsweredProbe(probe(), YesNoAnswer(0.5)), 0.8), ReviewItem)

    def test_an_uncertain_advisory_is_unsettled_not_sent_to_an_agent(self) -> None:
        advisory = probe(outcomes={"true": Outcome("advisory", "consider"), "false": Outcome(None)})
        assert isinstance(interpret(AnsweredProbe(advisory, YesNoAnswer(0.5)), 0.8), Unsettled)

    def test_options_reverse_and_two_answers_average(self) -> None:
        question = ChoiceQuestion("Q", {"a": "1", "b": "2"})
        reversed_question = reversed_options(question)
        assert isinstance(reversed_question, ChoiceQuestion) and list(reversed_question.criteria) == ["b", "a"]
        assert reversed_options(YES_NO) is YES_NO
        mean_yes = averaged(YesNoAnswer(0.9), YesNoAnswer(0.5))
        assert isinstance(mean_yes, YesNoAnswer) and mean_yes.probability == pytest.approx(0.7)
        mean = averaged(ChoiceAnswer("a", 0.6, {"a": 0.6, "b": 0.4}), ChoiceAnswer("b", 0.8, {"a": 0.2, "b": 0.8}))
        assert isinstance(mean, ChoiceAnswer) and mean.choice == "b" and mean.confidence == pytest.approx(0.6)
        assert averaged(YesNoAnswer(0.9), mean) == YesNoAnswer(0.9)

    def test_long_items_are_quoted_short(self) -> None:
        assert quoted("abcdef", 3) == "abc …" and quoted("abc", 3) == "abc"

    def test_a_location_renders_its_line_and_section(self) -> None:
        assert Location("a.md", 3, "Why").render() == "a.md:3 § Why" and Location("a.md").render() == "a.md"


class TestSubjects:
    def test_subjects_with_one_key_merge_and_empty_ones_drop(self) -> None:
        merged = merge_subjects([Subject("k", {"s": 1}, (probe("1"),)), Subject("k", {"s": 2}, (probe("2"),)), Subject("e", {}, ())])
        assert len(merged) == 1 and merged[0].state == {"s": 1} and [p.item for p in merged[0].probes] == ["1", "2"]

    def test_a_subject_splits_by_question_count(self) -> None:
        parts = split_subject(Subject("k", {}, (probe("1"), probe("2"), probe("3"))), 2)
        assert [part.key for part in parts] == ["k#0", "k#1"] and [len(part.probes) for part in parts] == [2, 1]


@dataclass
class FakeClient:
    """Answers yes with each probe item's probability; fails or reverses as told."""

    model: str = "judge-1"
    probabilities: dict[str, float] = field(default_factory=dict)
    failing_keys: tuple[str, ...] = ()
    requests: list[ClosedQuestionRequest] = field(default_factory=list)

    def answer(self, request: ClosedQuestionRequest) -> ClosedQuestionResult:
        self.requests.append(request)
        state = request.state if isinstance(request.state, Mapping) else {}
        if state.get("file") in self.failing_keys:
            raise ClosedQuestionError("down")
        answers = {key: YesNoAnswer(self.probabilities.get(question.instructions, 0.95)) for key, question in request.questions.items()}
        return ClosedQuestionResult(self.model, answers, 10 * len(answers), 1, 0.5, False)


@dataclass
class FileCheck:
    """A check asking one yes/no question per covered file, its instructions the file's path."""

    slug: str = "file-check"

    def plan(self, change_set: ChangeSet, context: GuardrailContext) -> GuardrailOutput:
        out = GuardrailOutput()
        for changed in covered_files(change_set, context):
            question = YesNoQuestion(changed.path)
            out.subjects.append(
                Subject(
                    changed.path,
                    {"file": changed.path, "text": changed.after_text or ""},
                    (Probe(self.slug, "per file", Location(changed.path), changed.path, question, PASS_OR_FLAG),),
                )
            )
        if context.description is None:
            out.findings.append(Finding(self.slug, "description", Location("(description)"), "violation", "write one", "", None))
        return out

    def conclude(self, answered: Sequence[AnsweredProbe], threshold: float, change_set: ChangeSet) -> GuardrailOutput:
        return conclude_each(answered, threshold)


@dataclass
class QuotingCheck:
    """A check sending only the path as state, quoting the file's text in its question and in an option."""

    slug: str = "quoting"

    def plan(self, change_set: ChangeSet, context: GuardrailContext) -> GuardrailOutput:
        out = GuardrailOutput()
        for changed in covered_files(change_set, context):
            text = changed.after_text or ""
            question = ChoiceQuestion(f"Is this signed? {text}", {"signed": {"covers": text, "not_for": "-"}, "unsigned": "no name"})
            outcomes = {"signed": Outcome(None), "unsigned": Outcome("violation", "sign it")}
            out.subjects.append(
                Subject(changed.path, {"file": changed.path}, (Probe(self.slug, "signed", Location(changed.path), "", question, outcomes),))
            )
        return out

    def conclude(self, answered: Sequence[AnsweredProbe], threshold: float, change_set: ChangeSet) -> GuardrailOutput:
        return conclude_each(answered, threshold)


def changes(*paths: str, texts: Mapping[str, str] | None = None) -> ChangeSet:
    files = tuple(
        ChangedFile(FileChange(path, None, "modified", ((1, "x"),), ()), None, (texts or {}).get(path, "after text")) for path in paths
    )
    return ChangeSet("main", "a" * 40, "WORKTREE", files, ())


class TestRunHybrid:
    def run(
        self,
        client: FakeClient,
        change_set: ChangeSet,
        closed_questions: ClosedQuestionSettings = CLOSED_QUESTIONS,
        details: list[str] | None = None,
    ) -> HybridRun:
        ticks = iter([0.0, 4.0])
        paths = frozenset(change_set.paths)
        return run_hybrid(
            change_set,
            {"file-check": FileCheck()},
            {"file-check": paths},
            "desc",
            client,
            closed_questions,
            details or [],
            clock=lambda: next(ticks),
        )

    def test_answers_become_findings_passes_and_items_for_the_agent(self) -> None:
        client = FakeClient(probabilities={"a.md": 0.95, "b.md": 0.05, "c.md": 0.5})
        run = self.run(client, changes("a.md", "b.md", "c.md"))
        assert [(f.location.path, f.verdict) for f in run.findings] == [("a.md", "violation")]
        assert [item.location.path for item in run.review] == ["c.md"]
        assert (len(run.requests), run.questions, run.input_tokens, run.output_tokens, run.seconds) == (3, 3, 30, 3, 4.0)
        assert run.cost(Decimal("0.5")) == Decimal("0.000015")

    def test_a_rule_based_finding_from_the_plan_is_kept(self) -> None:
        run = run_hybrid(
            changes("a.md"), {"file-check": FileCheck()}, {"file-check": frozenset({"a.md"})}, None, FakeClient(), CLOSED_QUESTIONS, []
        )
        assert [f.check for f in run.findings] == ["description", "per file"]

    def test_a_request_carrying_a_personal_detail_is_withheld_and_never_sent(self) -> None:
        client = FakeClient()
        run = self.run(client, changes("a.md", "b.md", texts={"a.md": f"{SECRET_NAME}!"}), details=[SECRET_NAME.casefold()])
        assert run.withheld == 1 and [item.reason for item in run.review] == [WITHHELD_REASON]
        assert all(SECRET_NAME.casefold() not in json.dumps(request.state).casefold() for request in client.requests)
        assert len(client.requests) == 1

    # Synthetic details, one per way an escaped serialization or a variant spelling hides a listed detail.
    @pytest.mark.parametrize(
        "detail, written",
        [
            ("Zoë Ångström", "Zoë Ångström"),  # non-ASCII letters, escaped by json.dumps
            ('Ann "Nan" Lee', 'Ann "Nan" Lee'),  # a double quote
            ("corp\\jdoe", "corp\\jdoe"),  # a backslash
            ("12 Elm Road\nSpringfield", "12 Elm Road\nSpringfield"),  # a line break
            ("Elm\tRoad", "Elm\tRoad"),  # a tab
            ("Mx 🙂 Doe", "Mx 🙂 Doe"),  # outside the Basic Multilingual Plane
            ("12 Elm Road Springfield", "12 Elm  Road\nSpringfield"),  # whitespace written differently
            ("12 Elm Road\nSpringfield", "12 Elm Road Springfield"),  # listed with a line break, written without
            ("Ann Lee", "Ann\u00a0Lee"),  # a no-break space
            ("Zoë", "Zoe\u0308"),  # listed composed, written decomposed
            ("Zoe\u0308", "Zoë"),  # listed decomposed, written composed
            ("Straße", "STRASSE"),  # full case folding, not lower-casing
            ("zoë ångström", "ZOË ÅNGSTRÖM"),  # case, non-ASCII
        ],
    )
    def test_a_listed_detail_is_withheld_however_the_text_spells_it(self, detail: str, written: str) -> None:
        client = FakeClient()
        run = self.run(client, changes("a.md", "b.md", texts={"a.md": f"Written by {written}."}), details=[detail])
        assert run.withheld == 1 and [item.location.path for item in run.review] == ["a.md"]
        assert len(client.requests) == 1 and client.requests[0].state == {"file": "b.md", "text": "after text"}

    def test_a_detail_quoted_in_a_question_or_its_options_is_withheld(self) -> None:
        client = FakeClient()
        checks = {"quoting": QuotingCheck()}
        change_set = changes("a.md", "b.md", texts={"a.md": 'Signed "Zoë Ångström"', "b.md": "plain"})
        run = run_hybrid(change_set, checks, {"quoting": frozenset(change_set.paths)}, "desc", client, CLOSED_QUESTIONS, ['"Zoë Ångström"'])
        assert run.withheld == 1 and [item.location.path for item in run.review] == ["a.md"] and len(client.requests) == 1

    def test_text_without_a_listed_detail_is_sent(self) -> None:
        client = FakeClient()
        run = self.run(
            client, changes("a.md", texts={"a.md": "Zoe Angstrom, Strase, Elm Road"}), details=["Zoë Ångström", "Straße", "12 Elm Road"]
        )
        assert run.withheld == 0 and len(client.requests) == 1

    def test_a_failed_request_sends_its_items_to_the_agent(self) -> None:
        run = self.run(FakeClient(failing_keys=("a.md",)), changes("a.md", "b.md"))
        assert (
            run.failed == 1 and [item.location.path for item in run.review] == ["a.md"] and "closed question failed" in run.review[0].reason
        )

    def test_uncertain_answers_are_asked_again_reversed_and_averaged_when_configured(self) -> None:
        client = FakeClient(probabilities={"a.md": 0.7})
        closed_questions = ClosedQuestionSettings("judge-1", Decimal(0), 0.8, 2, 2, reask_with_options_reversed=True)
        run = self.run(client, changes("a.md", "b.md"), closed_questions)
        assert len(client.requests) == 3  # two first asks, one second ask for the uncertain item only
        assert [item.location.path for item in run.review] == ["a.md"]


class TestHybridReport:
    RUN = HybridRun(
        "judge-1",
        ["file-check", "quiet"],
        findings=[Finding("file-check", "per file", Location("a.md", 2), "violation", "fix it", "item", 0.9)]
        + [Finding("file-check", "det", Location(f"f{n}.md"), "advisory", "same", "", None) for n in range(4)],
        review=[ReviewItem("file-check", "per file", Location("c.md"), "it", "uncertain (0.50 < 0.8)")],
        requests=[RequestRecord("a", 2, 1000, 1.0, True)],
        seconds=2.0,
    )

    def test_the_json_report_carries_counts_cost_and_items(self) -> None:
        data = json.loads(run_json(self.RUN, Decimal("0.5"), {"base": "main"}))
        assert (data["base"], data["requests"], data["questions"], data["cost_usd"], data["long_context_requests"]) == (
            "main",
            1,
            2,
            "0.0005",
            1,
        )
        assert data["findings"][0]["location"] == {"path": "a.md", "line": 2, "section": None} and len(data["review"]) == 1

    def test_the_markdown_report_groups_repeated_rule_based_findings(self) -> None:
        text = run_markdown(self.RUN, Decimal("0.5"), "branch against main")
        assert "| file-check | 1 | 0 | 0 | 4 | 1 |" in text and "| quiet | 0 | 0 | 0 | 0 | 0 |" in text
        assert "**advisory** (det, 4 places)" in text and "`a.md:2` **violation** (per file, 0.90)" in text
        assert "For the agent:" in text and "## quiet" not in text


class TestCompare:
    def test_places_match_by_guardrail_file_and_nearby_line(self) -> None:
        reference = [
            compare.Place("g", "a.md", 10, None, "violation", ""),
            compare.Place(None, "b.md", 5, None, "fixed", ""),
            compare.Place("g", "c.md", 1, None, "violation", ""),
        ]
        hybrid = [
            compare.Place("g", "a.md", 12, None, "violation", ""),
            compare.Place("h", "b.md", None, None, "advisory", ""),
            compare.Place("h", "c.md", 1, None, "violation", ""),
            compare.Place("g", "d.md", 1, "S", "violation", ""),
        ]
        result = compare.compare(reference, hybrid)
        assert [(r.path, h.path) for r, h in result.matched] == [("a.md", "a.md"), ("b.md", "b.md")]
        assert [p.path for p in result.reference_only] == ["c.md"] and [p.path for p in result.hybrid_only] == ["c.md", "d.md"]
        assert "places caught by hybrid:** 2 of 3" in compare.render(result, "agentic")

    def test_lines_far_apart_match_only_within_one_section(self) -> None:
        assert not compare.same_place(compare.Place("g", "a", 1, None, "", ""), compare.Place("g", "a", 9, None, "", ""))
        assert compare.same_place(compare.Place("g", "a", 1, "S", "", ""), compare.Place("g", "a", 9, "S", "", ""))

    def test_reports_agentic_findings_and_fix_commits_become_places(self) -> None:
        report = run_json(TestHybridReport.RUN, Decimal(0), {})
        assert (
            len(compare.hybrid_places(report, include_advisory=True)) == 5
            and len(compare.hybrid_places(report, include_advisory=False)) == 1
        )
        assert compare.agentic_places(json.dumps([{"guardrail": "g", "path": "a.md", "line": 3}]))[0] == compare.Place(
            "g", "a.md", 3, None, "", ""
        )
        diff = "diff --git a/a.md b/a.md\n--- a/a.md\n+++ b/a.md\n@@ -4 +4 @@\n-x\n+y\n@@ -9,2 +9 @@\n-z\n"
        assert [(p.path, p.line, p.guardrail) for p in compare.fix_places(diff)] == [("a.md", 4, None), ("a.md", 9, None)]


class TestEvaluation:
    def test_a_reference_is_scored_as_found_queued_missed_and_hybrid_only(self) -> None:
        reference = evaluation.reference_from_json(
            json.dumps(
                {
                    "name": "r",
                    "base": "b",
                    "head": "h",
                    "places": [
                        {"guardrail": "file-check", "path": "a.md", "line": 2},
                        {"guardrail": "file-check", "path": "c.md"},
                        {"guardrail": "file-check", "path": "z.md"},
                    ],
                }
            )
        )
        result, missed, hybrid_only = evaluation.score(reference, TestHybridReport.RUN, Decimal("0.5"))
        assert (result.total, result.found, result.queued, result.missed, result.caught) == (3, 1, 1, 1, 2)
        assert [p.path for p in missed] == ["z.md"] and hybrid_only == []
        line = json.loads(evaluation.log_line("trial", reference, result, "judge-1"))
        assert (line["label"], line["reference"], line["found"], line["estimated_cost_usd"]) == ("trial", "r", 1, "0.0005")
        assert "caught 2/3" in evaluation.summary("trial", reference, result)

    def test_experiments_are_appended_one_line_each(self, tmp_path: Path) -> None:
        evaluation.append_experiment(tmp_path, "{}")
        path = evaluation.append_experiment(tmp_path, "{}")
        assert path.read_text() == "{}\n{}\n"


CLOSED_QUESTIONS_CONFIG = {"model": "judge-1", "input_price_per_million_tokens": "0.5", "maximum_questions_per_request": 4}


def hybrid_config(**overrides: Any) -> dict[str, Any]:
    return (
        base_config(
            surfaces={"guidance": ["README.md"]},
            guardrails={"token-efficiency": ["guidance"], "standards-conformance": ["guidance"]},
            agent_models={"default": OPUS},
            closed_questions=CLOSED_QUESTIONS_CONFIG,
            forbidden_strings=["Unspoken"],
        )
        | overrides
    )


@pytest.fixture
def hybrid_engine(engine_repository: Path) -> Path:
    write_review_settings(engine_repository, hybrid_config())
    git(engine_repository, "init", "-q", "-b", "main")
    git(engine_repository, "add", "-A")
    git(engine_repository, "commit", "-q", "-m", "start")
    begin_change(engine_repository)
    readme = engine_repository / "README.md"
    readme.write_text(readme.read_text() + "\n## Added\n\nNew text.\n")
    return engine_repository


WORKSPACE_IDENTITY = f"workspace_uuid: {fixed_uuid(73, 4)}\nworkspace_slug: group\nworkspace_name: Group\n"


def set_permission(engine: Path, permission: dict[str, Any] | None = None) -> None:
    """The owners' permission to send the workspace's content, turned on by `permission` (by default, a mark under the
    owner's root grant in `OWNER_RECORDS`)."""
    enabled = {"value": True, "enabled_by": permission or GRANTED_PERMISSION}
    add_configuration(engine, "repository", {"workspace_content_permitted": enabled}, directory="group-managed")


def make_workspace(engine: Path) -> None:
    """Give the repository a workspace identity, which makes its content a workspace's, not framework content."""
    (engine / "workspace.yaml").write_text(WORKSPACE_IDENTITY)


def workspace_at_base(
    engine: Path, permitted: bool = False, permission: dict[str, Any] | None = None, records: dict[str, str] | None = None
) -> None:
    """Commit on `main` what makes the repository a workspace (its identity file), with or without its owner's permission
    and the members and grants behind it."""
    readme = engine / "README.md"
    edited = readme.read_text()
    git(engine, "checkout", "-q", "--", "README.md")
    git(engine, "checkout", "-q", "main")
    make_workspace(engine)
    git(engine, "add", "workspace.yaml")
    if permitted:
        set_permission(engine, permission)
        git(engine, "add", str(configuration_path(engine, "repository", "group-managed").relative_to(engine)))
    for relative, text in (records or {}).items():
        (engine / relative).parent.mkdir(parents=True, exist_ok=True)
        (engine / relative).write_text(text)
        git(engine, "add", relative)
    git(engine, "commit", "-q", "-am", "a workspace")
    git(engine, "checkout", "-q", "change")
    git(engine, "rebase", "-q", "main")
    readme.write_text(edited)


OWNER, OWNER_ROOT = fixed_uuid(70, 4), fixed_uuid(71, 4)
GRANTED_PERMISSION: dict[str, Any] = {
    **PERMISSION,
    "grant": {"record_kind": "grant", "record_uuid": OWNER_ROOT, "record_title": "A grant"},
    "covered_as": {"concerns": []},
}
OWNER_ROOT_MARK = f"{{member_uuid: {OWNER}, capability: grant-capability, ratified_on: 2026-11-27, source: https://example.invalid/r}}"
OWNER_RECORDS = {
    "members/owner.md": member_text(OWNER, "owner"),
    "grants/2026-11-27-own-content.md": grant_text(
        OWNER_ROOT,
        "2026-11-27-own-content",
        OWNER,
        "bootstrap",
        "  - {effect: allow, capabilities: [permit-workspace-content]}\n",
        OWNER_ROOT_MARK,
    ),
}


def git_output(root: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True, check=True).stdout.strip()


def fake_factory(client: FakeClient) -> battery.ClientFactory:
    return lambda main_checkout, model: client


CHECKS = {"token-efficiency": FileCheck("token-efficiency")}


class TestHybridReRun:
    """A re-run's hybrid guardrails are selected by, and read, only what changed since the head last reviewed."""

    def commit_the_reviewed_change(self, engine: Path) -> str:
        git(engine, "commit", "-q", "-am", "the change")
        return git_output(engine, "rev-parse", "HEAD")

    def test_a_fix_off_every_surface_runs_no_hybrid_guardrail(self, hybrid_engine: Path) -> None:
        reviewed_head = self.commit_the_reviewed_change(hybrid_engine)
        (hybrid_engine / "notes.txt").write_text("a fix\n")
        git(hybrid_engine, "add", "-A")
        client = FakeClient()
        whole = battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(FakeClient()))
        rerun = battery.run_hybrid_review(
            hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client), since_reviewed_head=reviewed_head
        )
        assert whole.run.guardrails == ["token-efficiency"]
        assert rerun.run.guardrails == [] and rerun.scope.change_set.paths == ["notes.txt"] and client.requests == []

    def test_a_fix_on_a_surface_is_reviewed_alone(self, hybrid_engine: Path) -> None:
        reviewed_head = self.commit_the_reviewed_change(hybrid_engine)
        readme = hybrid_engine / "README.md"
        readme.write_text(readme.read_text() + "\nA fix.\n")
        review = battery.run_hybrid_review(
            hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(FakeClient()), since_reviewed_head=reviewed_head
        )
        assert review.run.guardrails == ["token-efficiency"] and review.scope.change_set.since_reviewed_head == reviewed_head

    def test_a_since_reviewed_head_that_names_no_commit_is_refused(self, hybrid_engine: Path) -> None:
        self.commit_the_reviewed_change(hybrid_engine)
        with pytest.raises(InvalidArgument, match="names no commit"):
            battery.run_hybrid_review(
                hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(FakeClient()), since_reviewed_head="no-such"
            )

    def test_the_command_takes_since_reviewed_head(self, hybrid_engine: Path, capsys: pytest.CaptureFixture[str]) -> None:
        self.commit_the_reviewed_change(hybrid_engine)
        assert cli.main(["--root", str(hybrid_engine), "run-hybrid", "--since-reviewed-head", "no-such"]) == 2
        assert "names no commit" in capsys.readouterr().err


class TestHybridReview:
    def test_only_selected_guardrails_with_a_check_run(self, hybrid_engine: Path) -> None:
        client = FakeClient()
        review = battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", "desc", None, CHECKS, fake_factory(client))
        assert review.run.guardrails == ["token-efficiency"] and [f.location.path for f in review.run.findings] == ["README.md"]
        assert review.closed_questions.model == "judge-1"

    def test_a_guardrail_without_a_check_is_refused_by_name(self, hybrid_engine: Path) -> None:
        with pytest.raises(InvalidArgument, match="no hybrid guardrail exists for: standards-conformance"):
            battery.run_hybrid_review(
                hybrid_engine, None, "WORKTREE", None, frozenset({"standards-conformance"}), CHECKS, fake_factory(FakeClient())
            )

    def test_without_closed_question_settings_it_is_refused(self, hybrid_engine: Path) -> None:
        raw = hybrid_config()
        del raw["closed_questions"]
        write_review_settings(hybrid_engine, raw)
        with pytest.raises(MalformedRecord, match=r"review\.closed_questions is not set"):
            battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(FakeClient()))

    def test_a_workspace_without_its_owners_permission_sends_nothing(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine)
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="workspace"):
            battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_workspace_whose_base_commit_holds_the_permission_is_sent(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine, permitted=True, records=OWNER_RECORDS)
        client = FakeClient()
        battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert len(client.requests) == 1

    def test_a_permission_under_a_grant_that_does_not_entitle_it_sends_nothing(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine, permitted=True, permission=GRANTED_PERMISSION)
        client = FakeClient()
        # The settings refuse the permission as they resolve it, before the gate reads the base commit's.
        with pytest.raises((DisclosureRefused, MalformedRecord), match="does not entitle"):
            battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_permission_under_the_owners_root_grant_is_sent(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine, permitted=True, permission=GRANTED_PERMISSION, records=OWNER_RECORDS)
        client = FakeClient()
        battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert len(client.requests) == 1

    def test_a_permission_under_a_grant_in_an_unreachable_workspace_sends_nothing(self, hybrid_engine: Path) -> None:
        elsewhere = {**GRANTED_PERMISSION, "grant": {**GRANTED_PERMISSION["grant"], "workspace_uuid": fixed_uuid(72, 4)}}
        workspace_at_base(hybrid_engine, permitted=True, permission=elsewhere)
        # The settings check the mark against its grant as they resolve it, so the configuration is refused first.
        with pytest.raises((DisclosureRefused, MalformedRecord), match="cannot be checked"):
            battery.disclosure_gate(
                hybrid_engine,
                git_output(hybrid_engine, "rev-parse", "main"),
                battery.read_review_config(hybrid_engine),
                read_workspace=lambda _uuid: WorkspaceRecords(unresolved="absent"),
            )

    def test_a_change_adding_the_permission_does_not_open_the_gate(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine, records=OWNER_RECORDS)
        set_permission(hybrid_engine)
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="base commit"):
            battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_committed_change_adding_the_permission_does_not_open_the_gate(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine, records=OWNER_RECORDS)
        set_permission(hybrid_engine)
        git(hybrid_engine, "add", "-A")
        git(hybrid_engine, "commit", "-q", "-m", "permit myself")
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="base commit"):
            battery.run_hybrid_review(hybrid_engine, "main", "HEAD", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_change_removing_the_workspace_identity_does_not_open_the_gate(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine)
        (hybrid_engine / "workspace.yaml").unlink()
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="workspace"):
            battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_change_adding_a_workspace_identity_closes_the_gate(self, hybrid_engine: Path) -> None:
        make_workspace(hybrid_engine)
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="workspace"):
            battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_committed_change_adding_a_workspace_identity_closes_the_gate(self, hybrid_engine: Path) -> None:
        make_workspace(hybrid_engine)
        git(hybrid_engine, "add", "workspace.yaml")
        git(hybrid_engine, "commit", "-q", "-m", "no longer framework")
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="workspace"):
            battery.run_hybrid_review(hybrid_engine, "main", "HEAD", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_change_naming_a_members_and_grants_workspace_closes_the_gate(self, hybrid_engine: Path) -> None:
        # One test of an official repository (`guideline:members-and-grants` § Where Members and Grants Are Read, 1): a
        # repository naming the workspace that holds its members and grants is governed by them, so it is no framework content.
        add_configuration(hybrid_engine, "lint", {"members_and_grants_workspace_uuid": fixed_uuid(73, 4)})
        assert not battery.is_framework_content_at(hybrid_engine, "WORKTREE")
        assert battery.is_framework_content_at(hybrid_engine, "main"), "the base is still an official repository's"

    def test_a_base_naming_a_members_and_grants_workspace_is_no_framework_content(self, hybrid_engine: Path) -> None:
        git(hybrid_engine, "checkout", "-q", "--", "README.md")
        git(hybrid_engine, "checkout", "-q", "main")
        add_configuration(hybrid_engine, "lint", {"members_and_grants_workspace_uuid": fixed_uuid(73, 4)})
        git(hybrid_engine, "commit", "-q", "-am", "names a workspace")
        assert not battery.is_framework_content_at(hybrid_engine, "HEAD")
        assert battery.is_framework_content_at(hybrid_engine, "HEAD~1")

    def test_settings_naming_a_workspace_identity_file_make_it_no_framework_content(self, hybrid_engine: Path) -> None:
        add_configuration(hybrid_engine, "lint", {"workspace_identity_file": "workspace.yaml"})
        assert not battery.is_framework_content_at(hybrid_engine, "WORKTREE")

    def test_lint_settings_that_do_not_parse_make_it_no_framework_content(self, hybrid_engine: Path) -> None:
        configuration_path(hybrid_engine, "lint").write_text("members_and_grants_workspace_uuid: [unclosed\n")
        assert not battery.is_framework_content_at(hybrid_engine, "WORKTREE"), "fails closed"

    def test_a_repository_declaring_no_official_identity_is_no_framework_content(self, tmp_path: Path) -> None:
        git(tmp_path, "init", "-q", "-b", "main")
        assert not battery.is_framework_content_at(tmp_path, "WORKTREE")
        (tmp_path / ".engine-configuration" / "engine-managed").mkdir(parents=True)
        assert not battery.is_framework_content_at(tmp_path, "WORKTREE"), "the configuration directory marks nothing"

    def test_a_change_removing_the_engine_identity_closes_the_gate(self, hybrid_engine: Path) -> None:
        (hybrid_engine / "engine.yaml").unlink()
        assert not battery.is_framework_content_at(hybrid_engine, "WORKTREE")
        assert battery.is_framework_content_at(hybrid_engine, "main"), "the base is still an official repository's"
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="no official repository"):
            battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_change_withdrawing_the_permission_closes_the_gate(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine, permitted=True, records=OWNER_RECORDS)
        add_configuration(hybrid_engine, "repository", {"workspace_content_permitted": None}, directory="group-managed")
        # A change may close the gate it is reviewed under (`guideline:configuration` § A Change Cannot Loosen Its Own Rules).
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="workspace"):
            battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_change_removing_a_forbidden_string_still_has_it_withheld(self, hybrid_engine: Path) -> None:
        write_review_settings(hybrid_engine, hybrid_config(forbidden_strings=[]))
        readme = hybrid_engine / "README.md"
        readme.write_text(readme.read_text() + "Unspoken.\n")
        client = FakeClient()
        review = battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert review.run.withheld == 1 and client.requests == []

    def test_a_forbidden_string_the_change_adds_is_withheld_too(self, hybrid_engine: Path) -> None:
        write_review_settings(hybrid_engine, hybrid_config(forbidden_strings=["Newly Listed"]))
        readme = hybrid_engine / "README.md"
        readme.write_text(readme.read_text() + "Newly listed.\n")
        client = FakeClient()
        review = battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert review.run.withheld == 1 and client.requests == []

    def test_an_unresolvable_base_sends_nothing(self, hybrid_engine: Path) -> None:
        client = FakeClient()
        with pytest.raises(InvalidArgument, match="merge-base"):
            battery.run_hybrid_review(hybrid_engine, "no-such-branch", "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_base_commit_whose_settings_do_not_parse_sends_nothing(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine, permitted=True, records=OWNER_RECORDS)
        config = configuration_path(hybrid_engine, "review")
        good = config.read_text()
        readme = hybrid_engine / "README.md"
        edited = readme.read_text()
        git(hybrid_engine, "checkout", "-q", "--", "README.md")
        git(hybrid_engine, "checkout", "-q", "main")
        config.write_text("closed_questions: [\n")
        git(hybrid_engine, "commit", "-q", "-am", "break the settings")
        git(hybrid_engine, "checkout", "-q", "change")
        git(hybrid_engine, "merge", "-q", "-s", "ours", "main", "-m", "keep ours")
        config.write_text(good)
        readme.write_text(edited)
        client = FakeClient()
        # The sign-off its paths require is read from the same base, so the run stops there first.
        with pytest.raises((DisclosureRefused, MalformedRecord), match=r"review\.yaml at [0-9a-f]{12} does not parse"):
            battery.run_hybrid_review(hybrid_engine, "main", "WORKTREE", None, None, CHECKS, fake_factory(client))
        with pytest.raises(MalformedRecord, match=r"review\.yaml at main does not parse"):
            battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert client.requests == []

    def test_a_base_commit_missing_from_the_checkout_sends_nothing(self, hybrid_engine: Path) -> None:
        with pytest.raises(DisclosureRefused, match="not in this checkout"):
            battery.disclosure_gate(hybrid_engine, "0" * 40, battery.read_review_config(hybrid_engine))

    def test_an_evaluation_whose_base_cannot_be_resolved_sends_nothing(self, hybrid_engine: Path) -> None:
        add_configuration(hybrid_engine, "review", {"base": "no-such-branch"})
        commit_on_main(hybrid_engine, "name a base that does not exist")
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="cannot be resolved"):
            battery.evaluate_reference(
                hybrid_engine,
                evaluation.Reference("r", "main", "main", None, ()),
                None,
                CHECKS,
                fake_factory(client),
                checkout=lambda r, h: r,
            )
        assert client.requests == []

    def test_an_evaluation_ignores_a_base_the_working_tree_names(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine, records=OWNER_RECORDS)
        set_permission(hybrid_engine)
        add_configuration(hybrid_engine, "review", {"base": "change"})
        git(hybrid_engine, "add", "-A")
        git(hybrid_engine, "commit", "-q", "-m", "permit myself, measured against myself")
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="workspace"):
            battery.evaluate_reference(
                hybrid_engine,
                evaluation.Reference("r", "main", "change", None, ()),
                None,
                CHECKS,
                fake_factory(client),
                checkout=lambda root, head: root,
            )
        assert client.requests == []

    def test_a_review_ignores_a_base_the_working_tree_names(self, hybrid_engine: Path) -> None:
        git(hybrid_engine, "commit", "-q", "-am", "the change")
        readme = hybrid_engine / "README.md"
        readme.write_text(readme.read_text() + "Unspoken.\n")
        git(hybrid_engine, "commit", "-q", "-am", "a listed detail, committed")
        add_configuration(hybrid_engine, "review", {"base": "change"})
        client = FakeClient()
        review = battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert review.run.withheld == 1 and client.requests == []

    def test_an_evaluation_reads_the_gate_from_the_base_commit(self, hybrid_engine: Path) -> None:
        workspace_at_base(hybrid_engine, records=OWNER_RECORDS)
        git(hybrid_engine, "commit", "-q", "-am", "change")
        set_permission(hybrid_engine)
        reference = evaluation.Reference("r", "main", "change", None, ())
        client = FakeClient()
        with pytest.raises(DisclosureRefused, match="base commit"):
            battery.evaluate_reference(hybrid_engine, reference, None, CHECKS, fake_factory(client), checkout=lambda root, head: root)
        assert client.requests == []

    def test_forbidden_strings_are_the_personal_details_withheld(self, hybrid_engine: Path) -> None:
        readme = hybrid_engine / "README.md"
        readme.write_text(readme.read_text() + "Unspoken.\n")
        client = FakeClient()
        review = battery.run_hybrid_review(hybrid_engine, None, "WORKTREE", None, None, CHECKS, fake_factory(client))
        assert review.run.withheld == 1 and client.requests == []

    def test_a_past_change_is_evaluated_against_its_reference(self, hybrid_engine: Path) -> None:
        git(hybrid_engine, "commit", "-q", "-am", "change")
        reference = evaluation.Reference("r", "main", "change", None, (compare.Place("token-efficiency", "README.md", None, None, "", ""),))
        result = battery.evaluate_reference(
            hybrid_engine, reference, None, CHECKS, fake_factory(FakeClient()), checkout=lambda root, head: root
        )
        # The check's rule-based finding (no description) has no reference counterpart.
        assert (result.score.total, result.score.found, result.score.hybrid_only) == (1, 1, 1)


class TestHybridCli:
    def test_run_hybrid_writes_both_reports(
        self, hybrid_engine: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setattr(
            cli,
            "run_hybrid_review",
            functools.partial(battery.run_hybrid_review, guardrails=CHECKS, client_factory=fake_factory(FakeClient())),
        )
        assert cli.main(["--root", str(hybrid_engine), "run-hybrid", "--guardrails", "token-efficiency"]) == 0
        out = capsys.readouterr().out
        assert "# Hybrid run: change against main" in out
        report = Path(out.strip().rsplit("Report: ", 1)[1])
        assert json.loads(report.read_text())["guardrails"] == ["token-efficiency"] and report.with_suffix(".md").is_file()

    def test_compare_prints_the_comparison(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        git(tmp_path, "init", "-q", "-b", "main")
        report, agentic = tmp_path / "h.json", tmp_path / "a.json"
        report.write_text(run_json(TestHybridReport.RUN, Decimal(0), {}))
        agentic.write_text(json.dumps([{"guardrail": "file-check", "path": "a.md", "line": 3, "verdict": "violation"}]))
        assert cli.main(["--root", str(tmp_path), "compare", str(report), "--agentic", str(agentic)]) == 0
        assert "agentic places caught by hybrid:** 1 of 1" in capsys.readouterr().out

    def test_evaluate_logs_one_line(self, hybrid_engine: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
        git(hybrid_engine, "commit", "-q", "-am", "change")
        reference = hybrid_engine / "reference.json"
        reference.write_text(
            json.dumps({"name": "r", "base": "main", "head": "change", "places": [{"guardrail": "token-efficiency", "path": "README.md"}]})
        )
        evaluate = functools.partial(
            battery.evaluate_reference, guardrails=CHECKS, client_factory=fake_factory(FakeClient()), checkout=lambda root, head: root
        )
        monkeypatch.setattr(cli, "evaluate_reference", evaluate)
        out_report = hybrid_engine / "run.json"
        assert cli.main(["--root", str(hybrid_engine), "evaluate", str(reference), "--label", "trial", "--report", str(out_report)]) == 0
        assert "trial on r: caught 1/1" in capsys.readouterr().out and out_report.is_file()
        assert len((hybrid_engine / evaluation.EXPERIMENTS_LOG).read_text().splitlines()) == 1
