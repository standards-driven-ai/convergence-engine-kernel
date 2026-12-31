"""The hybrid guardrail for `guardrail:standard-form`: one yes/no question per changed guideline or pattern, asked against
the document's text after the change. A guideline is asked whether it states a shape; a pattern whether it guides a choice.
A confident yes is a violation; anything uncertain goes to the guardrail's agent. The questions restate the guardrail's
test so the service needs nothing else; the document stays its owner."""

from collections.abc import Sequence
from pathlib import PurePosixPath

from convergence_engine_kernel.document_kinds import DocumentKinds, kernel_kinds
from convergence_engine_kernel.review.hybrid.closed_questions import YesNoQuestion
from convergence_engine_kernel.review.hybrid.findings import AnsweredProbe, Location, Outcome, Probe
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailContext, GuardrailOutput, conclude_each, covered_files, quoted
from convergence_engine_kernel.review.hybrid.subjects import Subject
from convergence_engine_kernel.review.selection import ChangeSet

SLUG = "standard-form"
MAXIMUM_DOCUMENT_CHARACTERS = 12_000

GUIDELINE_QUESTION = YesNoQuestion(
    "Does this guideline hold a section whose content is a shape to apply rather than guidance? A guideline guides how "
    "work is done and how to choose: criteria, tiers, trade-offs, when to do what. A shape is what a pattern states: the "
    "fields of a message or file and what each holds, a format, a schema, a fixed layout, how a name is formed, a "
    "function's signature. Naming a shape in passing, or a short example of the work, is not a shape section.",
    true="a section of the guideline states a shape to apply, which belongs in a pattern",
    false="every section guides how the work is done or chosen, naming shapes only in passing",
)
PATTERN_QUESTION = YesNoQuestion(
    "Does this pattern guide a choice rather than state one shape? A pattern states one shape to apply: each part, what "
    "it holds, its values, an example. It guides a choice when it weighs options, sets criteria or tiers, or says when to "
    "use one shape over another.",
    true="the pattern weighs options or sets criteria for choosing, which belongs in a guideline",
    false="the pattern states one shape and how to apply it",
)
GUIDELINE_OUTCOMES = {
    "true": Outcome("violation", "Move the section that states a shape into a pattern, and cite the pattern from the guideline"),
    "false": Outcome(None),
}
PATTERN_OUTCOMES = {
    "true": Outcome("violation", "Move the guidance on choosing into a guideline that cites this pattern"),
    "false": Outcome(None),
}
ASKED = {"guideline": (GUIDELINE_QUESTION, GUIDELINE_OUTCOMES), "pattern": (PATTERN_QUESTION, PATTERN_OUTCOMES)}


def document_kind_of(path: str, kinds: DocumentKinds) -> str | None:
    """`guideline` or `pattern` for a document of either kind, at its home in the repository or inside a standard module."""
    parts = PurePosixPath(path).parts
    for start in range(len(parts)):
        located = kinds.locate(PurePosixPath(*parts[start:]))
        if located is not None:
            return located.kind.name if located.kind.name in ASKED else None
    return None


class StandardFormGuardrail:
    slug = SLUG

    def __init__(self, kinds: DocumentKinds | None = None) -> None:
        self._kinds = kinds

    def plan(self, change_set: ChangeSet, context: GuardrailContext) -> GuardrailOutput:
        kinds = self._kinds or kernel_kinds()
        out = GuardrailOutput()
        for changed in covered_files(change_set, context):
            kind_name = document_kind_of(changed.path, kinds)
            if kind_name is None or changed.after_text is None:
                continue
            question, outcomes = ASKED[kind_name]
            probe = Probe(SLUG, f"is it a {kind_name}", Location(changed.path, None), f"the {kind_name} {changed.path}", question, outcomes)
            state = {"document_kind": kind_name, "file": changed.path, "text": quoted(changed.after_text, MAXIMUM_DOCUMENT_CHARACTERS)}
            out.subjects.append(Subject(f"{SLUG}:{changed.path}", state, (probe,)))
        return out

    def conclude(self, answered: Sequence[AnsweredProbe], threshold: float, change_set: ChangeSet) -> GuardrailOutput:
        return conclude_each(answered, threshold)
