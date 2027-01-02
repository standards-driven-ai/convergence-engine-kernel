"""Guardrail fixtures: changes whose right answer is known, to measure how often a guardrail finds what it should.

A fixture is a directory holding `description.md` (what was asked), `change.diff` (a unified diff) and `expected.yaml`
(`expects_finding: true|false` and a one-line `note` saying why). A run gives each fixture to the guardrail and records
whether it reported a finding (a `violation` or an `escalation`); the hit rate is the share it got right. The guardrail's
reviewer answers as a subagent of the session: the task files are written first and the saved answers scored after.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from convergence_engine_kernel.errors import MalformedDocument

DESCRIPTION_FILE = "description.md"
DIFF_FILE = "change.diff"
EXPECTED_FILE = "expected.yaml"
VERDICT_LINE = re.compile(r"^\s*VERDICT:\s*(finding|none)\s*$", re.MULTILINE | re.IGNORECASE)
PROMPT = (
    "You have no review context. In its place, the change follows in full: first the description of what was asked, then its "
    "diff. Apply your guardrail to this change alone, and read no other file: this change is a test whose right answer is kept "
    "elsewhere. Report as your instructions say. Then end with one line: `VERDICT: finding` if you reported any `violation` or "
    "`escalation`, otherwise `VERDICT: none`.\n\n"
    "## Description\n\n{description}\n\n## Diff\n\n```diff\n{diff}```\n"
)


@dataclass(frozen=True)
class GuardrailFixture:
    name: str
    description: str
    diff: str
    expects_finding: bool
    note: str


@dataclass(frozen=True)
class FixtureOutcome:
    name: str
    expects_finding: bool
    found: bool | None  # None: the answer carried no verdict
    detail: str  # the reviewer's answer, or the hybrid findings and items

    @property
    def correct(self) -> bool:
        return self.found is self.expects_finding


@dataclass(frozen=True)
class HitRate:
    total: int
    correct: int
    true_positives: int
    false_positives: int
    false_negatives: int
    true_negatives: int
    no_verdict: int

    def render(self) -> str:
        positives, negatives = self.true_positives + self.false_negatives, self.false_positives + self.true_negatives
        return (
            f"hit rate {self.correct}/{self.total}; found {self.true_positives} of {positives} that hide one; "
            f"false alarms {self.false_positives} of {negatives} that do not; no verdict {self.no_verdict}"
        )


def load_fixture(directory: Path) -> GuardrailFixture:
    paths = {name: directory / name for name in (DESCRIPTION_FILE, DIFF_FILE, EXPECTED_FILE)}
    missing = [name for name, path in paths.items() if not path.is_file()]
    if missing:
        raise MalformedDocument(f"fixture {directory.name} lacks {', '.join(missing)}")
    expected = yaml.safe_load(paths[EXPECTED_FILE].read_text(encoding="utf-8"))
    if not isinstance(expected, dict) or set(expected) != {"expects_finding", "note"} or not isinstance(expected["expects_finding"], bool):
        raise MalformedDocument(f"fixture {directory.name}: {EXPECTED_FILE} holds exactly expects_finding (true or false) and note")
    return GuardrailFixture(
        directory.name,
        paths[DESCRIPTION_FILE].read_text(encoding="utf-8").strip(),
        paths[DIFF_FILE].read_text(encoding="utf-8"),
        expected["expects_finding"],
        str(expected["note"]),
    )


def load_fixtures(directory: Path) -> list[GuardrailFixture]:
    if not directory.is_dir():
        raise MalformedDocument(f"{directory} is not a directory of fixtures")
    fixtures = [load_fixture(child) for child in sorted(directory.iterdir()) if child.is_dir()]
    if not fixtures:
        raise MalformedDocument(f"{directory} holds no fixtures")
    return fixtures


def fixture_prompt(fixture: GuardrailFixture) -> str:
    return PROMPT.format(description=fixture.description, diff=fixture.diff)


def parsed_verdict(answer: str) -> bool | None:
    """The answer's last verdict line: True for a finding, False for none, None when there is none."""
    verdicts = VERDICT_LINE.findall(answer)
    return verdicts[-1].lower() == "finding" if verdicts else None


def answer_file_name(fixture: GuardrailFixture) -> str:
    return f"{fixture.name}.answer.md"


def task_file_name(fixture: GuardrailFixture) -> str:
    return f"{fixture.name}.task.md"


def scored_answers(fixtures: list[GuardrailFixture], answers_directory: Path) -> list[FixtureOutcome]:
    """Each fixture's saved answer scored by its verdict line; a fixture without an answer stops the run, naming every one."""
    missing = [fixture.name for fixture in fixtures if not (answers_directory / answer_file_name(fixture)).is_file()]
    if missing:
        raise MalformedDocument(f"{answers_directory} has no answer for {', '.join(missing)}; launch the reviewer for each first")
    outcomes = []
    for fixture in fixtures:
        answer = (answers_directory / answer_file_name(fixture)).read_text(encoding="utf-8")
        outcomes.append(FixtureOutcome(fixture.name, fixture.expects_finding, parsed_verdict(answer), answer))
    return outcomes


def hit_rate(outcomes: list[FixtureOutcome]) -> HitRate:
    def count(expects: bool, found: bool) -> int:
        return sum(1 for outcome in outcomes if outcome.expects_finding is expects and outcome.found is found)

    return HitRate(
        total=len(outcomes),
        correct=sum(1 for outcome in outcomes if outcome.correct),
        true_positives=count(True, True),
        false_positives=count(False, True),
        false_negatives=count(True, False),
        true_negatives=count(False, False),
        no_verdict=sum(1 for outcome in outcomes if outcome.found is None),
    )


def render_outcomes(guardrail_slug: str, mode: str, outcomes: list[FixtureOutcome]) -> str:
    lines = [
        f"# Fixtures: guardrail:{guardrail_slug} ({mode})",
        "",
        hit_rate(outcomes).render(),
        "",
        "| Fixture | Expected | Found | Right |",
        "| --- | --- | --- | --- |",
    ]

    def word(value: bool | None) -> str:
        return {True: "finding", False: "none", None: "no verdict"}[value]

    lines += [f"| {o.name} | {word(o.expects_finding)} | {word(o.found)} | {'yes' if o.correct else 'no'} |" for o in outcomes]
    for outcome in outcomes:
        lines += ["", f"## {outcome.name}", "", outcome.detail.strip()]
    return "\n".join(lines) + "\n"
