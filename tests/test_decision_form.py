"""A Decision declares its form: a weighed Decision names at least two options, and a directive holds one fixed line in
place of them, so a review tells an instruction from a choice whose options went missing
(decision:2026-11-25-a-ruling-becomes-a-decision-in-its-owning-repository-and-merges-with-its-change)."""

from pathlib import Path

import pytest

from convergence_engine_kernel.lint.checks import DIRECTIVE_LINE, decision_form_problem
from tests.conftest import check_ids, lint

TWO_OPTIONS = ["", "### Keep it (chosen)", "", "Why.", "", "### Drop it", "", "Why not."]


class TestDecisionFormProblem:
    def test_a_weighed_decision_with_two_options_passes(self) -> None:
        assert decision_form_problem("weighed", TWO_OPTIONS) is None

    @pytest.mark.parametrize("lines", [[], ["### Keep it (chosen)", "Why."], ["Only prose, no option."]])
    def test_a_weighed_decision_with_fewer_than_two_options_is_reported(self, lines: list[str]) -> None:
        problem = decision_form_problem("weighed", lines)
        assert problem is not None and "decision_form: directive" in problem

    def test_a_directive_holds_the_fixed_line(self) -> None:
        assert decision_form_problem("directive", ["", DIRECTIVE_LINE, ""]) is None

    @pytest.mark.parametrize(
        "lines",
        [[], TWO_OPTIONS, [DIRECTIVE_LINE, "### An invented option"], ["No alternative was weighed."]],
    )
    def test_a_directive_with_anything_else_is_reported(self, lines: list[str]) -> None:
        problem = decision_form_problem("directive", lines)
        assert problem is not None and DIRECTIVE_LINE in problem


def a_decision(form_line: str, options: str) -> str:
    return (
        "---\ndecision_uuid: 3f1c2a7e-9b4d-4e8a-8c1f-2d6e5a7b9c01\ndecision_slug: 2026-11-25-keep-it\n"
        'title: "Keep It"\ndocument_schema_version: 4\nscope: {scope_kind: repository-wide}\ndecided_on: 2026-11-25\n'
        f"concerns: [documentation]\n{form_line}---\n\n"
        "# Keep It\n\n## Challenge Statement\n\nWhy.\n\n## Decision\n\nKeep it.\n\n## Rationale\n\nBecause.\n\n"
        "**When to revisit:** never.\n\n"
        f"## Options Considered\n\n{options}\n\n## Consequences\n\nNone.\n\n## Authors and Contributors\n\n"
        "- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`\n"
    )


class TestLintReadsTheForm:
    def write(self, root: Path, text: str) -> None:
        path = root / "decisions/2026/11/2026-11-25-keep-it.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_a_directive_with_the_line_passes(self, engine_repository: Path) -> None:
        self.write(engine_repository, a_decision("decision_form: directive\n", DIRECTIVE_LINE))
        assert "DECISION_FORM" not in check_ids(lint(engine_repository))

    def test_a_decision_with_one_option_and_no_form_is_reported(self, engine_repository: Path) -> None:
        self.write(engine_repository, a_decision("", "### Keep it (chosen)\n\nWhy."))
        assert "DECISION_FORM" in check_ids(lint(engine_repository))

    def test_a_form_outside_the_registry_is_reported(self, engine_repository: Path) -> None:
        self.write(engine_repository, a_decision("decision_form: instruction\n", DIRECTIVE_LINE))
        assert "FIELD_VALUE" in check_ids(lint(engine_repository))
