"""What every hybrid guardrail provides: a plan (questions to ask, rule-based findings) and a conclusion.

A hybrid guardrail plans in code: it finds every item in the change, settles what code can, and asks one narrow question per
remaining item. It concludes from the answers: each becomes a finding, an item for the guardrail's agent, or an
unsettled advisory. The kernel's own are `kernel_hybrid_guardrails()`; an engine's own, named by `engine_guardrails` in
its `.engine-review.yaml`, run beside them (`engine_guardrails.py`).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from convergence_engine_kernel.review.hybrid.findings import AnsweredProbe, Finding, ReviewItem, Unsettled, interpret
from convergence_engine_kernel.review.hybrid.subjects import Subject
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet


@dataclass(frozen=True)
class GuardrailContext:
    paths: frozenset[str]  # the changed paths the guardrail's surfaces cover
    description: str | None = None  # the draft pull request description, for guardrails that read it


@dataclass
class GuardrailOutput:
    """Accumulated while a hybrid guardrail plans or concludes."""

    subjects: list[Subject] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    review: list[ReviewItem] = field(default_factory=list)
    unsettled: list[Unsettled] = field(default_factory=list)


class HybridGuardrail(Protocol):
    slug: str

    def plan(self, change_set: ChangeSet, context: GuardrailContext) -> GuardrailOutput: ...

    def conclude(self, answered: Sequence[AnsweredProbe], threshold: float, change_set: ChangeSet) -> GuardrailOutput: ...


def conclude_each(answered: Sequence[AnsweredProbe], threshold: float) -> GuardrailOutput:
    out = GuardrailOutput()
    for probe_answer in answered:
        result = interpret(probe_answer, threshold)
        if isinstance(result, Finding):
            out.findings.append(result)
        elif isinstance(result, ReviewItem):
            out.review.append(result)
        elif isinstance(result, Unsettled):
            out.unsettled.append(result)
    return out


def covered_files(change_set: ChangeSet, context: GuardrailContext) -> list[ChangedFile]:
    return [changed for changed in change_set.files if changed.path in context.paths]


def quoted(text: str, limit: int = 600) -> str:
    return text if len(text) <= limit else text[:limit] + " …"


def kernel_hybrid_guardrails() -> dict[str, HybridGuardrail]:
    """The kernel's own hybrid guardrails, by guardrail slug."""
    from convergence_engine_kernel.review.hybrid.external_claims import ExternalClaimsGuardrail  # imports this Python module
    from convergence_engine_kernel.review.hybrid.hidden_choice import HiddenChoiceGuardrail  # imports this Python module
    from convergence_engine_kernel.review.hybrid.standard_form import StandardFormGuardrail  # imports this Python module

    guardrails: list[HybridGuardrail] = [HiddenChoiceGuardrail(), ExternalClaimsGuardrail(), StandardFormGuardrail()]
    return {guardrail.slug: guardrail for guardrail in guardrails}
