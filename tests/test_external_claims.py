"""guardrail:external-claims: its hybrid guardrail (what it reads, what code settles, what it asks) and its fixtures."""

from collections.abc import Sequence

import pytest

from convergence_engine_kernel.review.battery import fixture_change_set
from convergence_engine_kernel.review.diff import FileChange
from convergence_engine_kernel.review.fixtures import load_fixtures
from convergence_engine_kernel.review.hybrid.closed_questions import ChoiceAnswer, ChoiceQuestion, YesNoAnswer
from convergence_engine_kernel.review.hybrid.external_claims import (
    ExternalClaimsGuardrail,
    added_comments,
    prose_line_numbers,
    sentences,
)
from convergence_engine_kernel.review.hybrid.findings import AnsweredProbe, Probe
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailContext, kernel_hybrid_guardrails
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet
from tests.test_review import KERNEL_ROOT

FIXTURES = KERNEL_ROOT / "tests" / "fixtures" / "guardrails" / "external-claims"
PRICE = "The service charges forty cents per million input tokens for its smallest model."
CITED_PRICE = PRICE[:-1] + " ([Pricing](https://example.com/pricing), the service's own page, read 2026-12-08)."


def changed(path: str, added: Sequence[str], after_text: str | None = None, first_line: int = 1) -> ChangedFile:
    lines = tuple((first_line + offset, text) for offset, text in enumerate(added))
    return ChangedFile(FileChange(path, None, "modified", lines, ()), None, after_text)


def plan(*files: ChangedFile) -> list[Probe]:
    change_set = ChangeSet("main", "a" * 40, "WORKTREE", files, ())
    out = ExternalClaimsGuardrail().plan(change_set, GuardrailContext(frozenset(f.path for f in files)))
    return [probe for subject in out.subjects for probe in subject.probes]


class TestWhatIsRead:
    def test_sentences_split_on_ends_and_drop_markers_labels_and_dividers(self) -> None:
        assert sentences("- **Why.** It runs once. Lint runs often.") == ["It runs once.", "Lint runs often."]
        assert sentences("| a | b |") == ["| a | b |"]
        assert sentences("|---|---|") == [] and sentences("## Heading") == [] and sentences("```python") == []

    def test_prose_starts_after_the_front_matter_and_skips_fences(self) -> None:
        text = "---\ntitle: x\n---\n\nProse.\n```\ncode\n```\nMore.\n"
        assert prose_line_numbers(text) == frozenset({4, 5, 9})

    def test_consecutive_comment_lines_are_one_comment(self) -> None:
        file = changed("a.yaml", ["# The service allows", "# ten requests a second.", "key: 1", "# Another one."], first_line=3)
        assert added_comments(file) == [(3, "The service allows ten requests a second."), (6, "Another one.")]

    def test_programming_language_files_and_short_items_are_not_asked_about(self) -> None:
        assert plan(changed("a.py", [f"# {PRICE}"]), changed("b.md", ["Too short to assert."])) == []

    def test_front_matter_and_fenced_lines_of_a_full_file_are_skipped(self) -> None:
        text = f"---\ntitle: {PRICE}\n---\n```\n{PRICE}\n```\n"
        assert plan(changed("a.md", [f"title: {PRICE}", "```", PRICE, "```"], text, first_line=2)) == []

    def test_without_the_files_text_fenced_added_lines_are_still_skipped(self) -> None:
        assert plan(changed("a.md", ["```", PRICE, "```"])) == []


class TestWhatIsAsked:
    def test_an_uncited_sentence_is_asked_its_kind_and_whether_it_claims_an_absence(self) -> None:
        probes = plan(changed("a.md", [PRICE]))
        assert [probe.check for probe in probes] == ["cited or marked", "absence claim"]
        assert isinstance(probes[0].question, ChoiceQuestion) and probes[0].outcomes["external_fact"].verdict == "violation"

    def test_a_cited_sentence_is_asked_whether_the_source_owns_the_fact(self) -> None:
        assert [probe.check for probe in plan(changed("a.md", [CITED_PRICE]))] == ["owning source", "absence claim"]

    def test_a_marked_or_secondhand_citation_is_not_asked_about_its_owner(self) -> None:
        marked = PRICE[:-1] + ", TODO(verify)."
        secondhand = CITED_PRICE.replace("the service's own page", "a secondhand article")
        assert [probe.check for probe in plan(changed("a.md", [marked, secondhand]))] == ["absence claim", "absence claim"]

    def test_a_sentence_naming_its_search_is_not_asked_about_an_absence(self) -> None:
        searched = "The documentation searched on 2026-12-08 states no rate limit for the deployment API."
        assert [probe.check for probe in plan(changed("a.md", [searched]))] == ["cited or marked"]

    def test_each_file_is_one_subject_carrying_its_added_lines(self) -> None:
        files = (changed("a.md", [PRICE]), changed("b.toml", [f"# {PRICE}"]))
        change_set = ChangeSet("main", "a" * 40, "WORKTREE", files, ())
        subjects = ExternalClaimsGuardrail().plan(change_set, GuardrailContext(frozenset({"a.md", "b.toml"}))).subjects
        assert [subject.state["file"] for subject in subjects] == ["a.md", "b.toml"]
        assert subjects[1].state["added_lines"] == f"# {PRICE}"

    def test_a_file_off_the_guardrails_surfaces_is_not_read(self) -> None:
        change_set = ChangeSet("main", "a" * 40, "WORKTREE", (changed("a.md", [PRICE]),), ())
        assert ExternalClaimsGuardrail().plan(change_set, GuardrailContext(frozenset())).subjects == []


class TestConclusions:
    @staticmethod
    def kind(choice: str, confidence: float) -> ChoiceAnswer:
        rest = (1 - confidence) / 5
        options = ("external_fact", "general_knowledge", "own_claim", "internal", "instruction", "other")
        return ChoiceAnswer(choice, confidence, {option: confidence if option == choice else rest for option in options})

    def conclude(self, answers: Sequence[tuple[Probe, ChoiceAnswer | YesNoAnswer]]) -> tuple[list[str], list[str]]:
        answered = [AnsweredProbe(probe, answer) for probe, answer in answers]
        out = ExternalClaimsGuardrail().conclude(answered, 0.8, ChangeSet("main", "a", "WORKTREE", (), ()))
        return [f"{f.check}:{f.verdict}" for f in out.findings], [item.check for item in out.review]

    def test_a_confident_external_fact_without_a_citation_is_a_violation(self) -> None:
        kind, absence = plan(changed("a.md", [PRICE]))
        assert self.conclude([(kind, self.kind("external_fact", 0.9)), (absence, YesNoAnswer(0.05))]) == (["cited or marked:violation"], [])

    def test_passing_kinds_pool_their_confidence(self) -> None:
        kind = plan(changed("a.md", [PRICE]))[0]
        split = ChoiceAnswer("own_claim", 0.5, {"external_fact": 0.05, "own_claim": 0.5, "internal": 0.45})
        assert self.conclude([(kind, split)]) == ([], [])

    def test_doubt_goes_to_the_agent(self) -> None:
        kind, absence = plan(changed("a.md", [PRICE]))
        assert self.conclude([(kind, self.kind("external_fact", 0.5)), (absence, YesNoAnswer(0.5))]) == (
            [],
            ["cited or marked", "absence claim"],
        )

    def test_an_unowned_source_and_an_unsearched_absence_are_violations(self) -> None:
        owner, absence = plan(changed("a.md", [CITED_PRICE]))
        found, _ = self.conclude([(owner, YesNoAnswer(0.1)), (absence, YesNoAnswer(0.9))])
        assert found == ["owning source:violation", "absence claim:violation"]


class TestRegistrationAndFixtures:
    def test_it_is_among_the_kernels_checks(self) -> None:
        assert "external-claims" in kernel_hybrid_guardrails()

    def test_the_fixtures_hold_cases_on_both_sides(self) -> None:
        fixtures = load_fixtures(FIXTURES)
        assert len(fixtures) == 6 and sum(f.expects_finding for f in fixtures) == 3

    @pytest.mark.parametrize("name", ["exempt-python-comment"])
    def test_an_exempt_fixture_asks_nothing(self, name: str) -> None:
        fixture = next(f for f in load_fixtures(FIXTURES) if f.name == name)
        change_set = fixture_change_set(fixture)
        assert ExternalClaimsGuardrail().plan(change_set, GuardrailContext(frozenset(change_set.paths))).subjects == []

    def test_every_other_fixture_asks_about_its_added_statement(self) -> None:
        for fixture in load_fixtures(FIXTURES):
            if fixture.name == "exempt-python-comment":
                continue
            change_set = fixture_change_set(fixture)
            subjects = ExternalClaimsGuardrail().plan(change_set, GuardrailContext(frozenset(change_set.paths))).subjects
            assert len(subjects) == 1 and subjects[0].probes, fixture.name
