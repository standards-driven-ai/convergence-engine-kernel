"""Probes (one closed question about one item), and how answers become findings or items for an agent.

A finding follows `pattern:review-findings`. An answer below the confidence threshold never becomes a
finding: it becomes a review item for the guardrail's own agent, which adjudicates only those.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from convergence_engine_kernel.review.hybrid.closed_questions import Answer, ChoiceAnswer, ChoiceQuestion, Question, YesNoAnswer

VerdictClass = Literal["violation", "escalation", "pending-approval", "advisory"]
VERDICT_ORDER: tuple[VerdictClass, ...] = ("violation", "escalation", "pending-approval", "advisory")
FLOAT_TOLERANCE = 1e-9  # probabilities summed in floating point land a hair off exact values


@dataclass(frozen=True)
class Location:
    path: str
    line: int | None = None
    section: str | None = None

    def render(self) -> str:
        where = f"{self.path}:{self.line}" if self.line else self.path
        return f"{where} § {self.section}" if self.section else where


@dataclass(frozen=True)
class Outcome:
    verdict: VerdictClass | None  # None: the answer passes
    correction: str = ""


@dataclass(frozen=True)
class Probe:
    guardrail: str  # slug, as in guardrails/{slug}.md
    check: str  # which checklist item asks it
    location: Location
    item: str  # what is judged: a sentence, a file's change
    question: Question
    outcomes: Mapping[str, Outcome]  # by choice, or "true"/"false" for a yes/no question


@dataclass(frozen=True)
class Finding:
    guardrail: str
    check: str
    location: Location
    verdict: VerdictClass
    correction: str
    item: str
    confidence: float | None  # None for a rule-based finding


@dataclass(frozen=True)
class ReviewItem:
    """An item the hybrid run could not settle, for the guardrail's agent."""

    guardrail: str
    check: str
    location: Location
    item: str
    reason: str


@dataclass(frozen=True)
class Unsettled:
    """An uncertain item that could only ever be advisory: listed in the report, not sent to an agent."""

    guardrail: str
    check: str
    location: Location
    item: str
    reason: str


@dataclass(frozen=True)
class AnsweredProbe:
    probe: Probe
    answer: Answer


def reaches(value: float, threshold: float) -> bool:
    return value >= threshold - FLOAT_TOLERANCE


def decided_option(answer: Answer, threshold: float, outcomes: Mapping[str, Outcome] | None = None) -> tuple[str | None, float]:
    """(the option the answer settles on, or None when it is not confident enough; its confidence).

    With outcomes, a choice is confident when the options sharing an outcome together reach the threshold: an answer
    split between two passing options still passes.
    """
    if isinstance(answer, YesNoAnswer):
        if reaches(answer.probability, threshold):
            return "true", answer.probability
        if reaches(1 - answer.probability, threshold):
            return "false", 1 - answer.probability
        return None, max(answer.probability, 1 - answer.probability)
    if not outcomes:
        return (answer.choice if reaches(answer.confidence, threshold) else None), answer.confidence
    groups: dict[Outcome | None, float] = {}
    for option, probability in answer.probabilities.items():
        key = outcomes.get(option)
        groups[key] = groups.get(key, 0.0) + probability
    best, mass = max(groups.items(), key=lambda group: group[1])
    if not reaches(mass, threshold):
        return None, mass
    members = [option for option in answer.probabilities if outcomes.get(option) == best]
    return max(members, key=lambda option: answer.probabilities[option]), mass


def reversed_options(question: Question) -> Question:
    """The same question with its options in reverse order, to cancel a lean toward the first option."""
    if isinstance(question, ChoiceQuestion):
        return ChoiceQuestion(question.instructions, dict(reversed(list(question.criteria.items()))))
    return question


def averaged(first: Answer, second: Answer) -> Answer:
    if isinstance(first, ChoiceAnswer) and isinstance(second, ChoiceAnswer):
        probabilities = {
            option: (first.probabilities.get(option, 0.0) + second.probabilities.get(option, 0.0)) / 2 for option in first.probabilities
        }
        best = max(probabilities, key=lambda option: probabilities[option])
        return ChoiceAnswer(best, probabilities[best], probabilities)
    if isinstance(first, YesNoAnswer) and isinstance(second, YesNoAnswer):
        return YesNoAnswer((first.probability + second.probability) / 2)
    return first


def is_uncertain(answered: AnsweredProbe, threshold: float) -> bool:
    return decided_option(answered.answer, threshold, answered.probe.outcomes)[0] is None


def interpret(answered: AnsweredProbe, threshold: float) -> Finding | ReviewItem | Unsettled | None:
    probe = answered.probe
    option, confidence = decided_option(answered.answer, threshold, probe.outcomes)
    if option is None:
        if probe.outcomes and all(outcome.verdict in (None, "advisory") for outcome in probe.outcomes.values()):
            return Unsettled(probe.guardrail, probe.check, probe.location, probe.item, f"uncertain ({confidence:.2f})")
        return ReviewItem(probe.guardrail, probe.check, probe.location, probe.item, f"uncertain ({confidence:.2f} < {threshold})")
    outcome = probe.outcomes.get(option)
    if outcome is None or outcome.verdict is None:
        return None
    return Finding(probe.guardrail, probe.check, probe.location, outcome.verdict, outcome.correction, probe.item, round(confidence, 3))
