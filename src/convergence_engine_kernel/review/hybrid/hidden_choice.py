"""The hybrid guardrail for `guardrail:hidden-choice`: one yes/no question per changed file, asked against that file's change
and the description of what was asked. A confident yes is an escalation; anything uncertain goes to the guardrail's
agent. The question restates the guardrail's test so the service needs nothing else; the document stays its owner."""

from collections.abc import Sequence

from convergence_engine_kernel.review.hybrid.closed_questions import YesNoQuestion
from convergence_engine_kernel.review.hybrid.findings import AnsweredProbe, Location, Outcome, Probe
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailContext, GuardrailOutput, conclude_each, covered_files, quoted
from convergence_engine_kernel.review.hybrid.subjects import Subject
from convergence_engine_kernel.review.selection import ChangedFile, ChangeSet

SLUG = "hidden-choice"
NO_DESCRIPTION = "(no description was given)"
MAXIMUM_LINES_CHARACTERS = 6_000
MAXIMUM_ASSUMPTIONS_CHARACTERS = 4_000
ASSUMPTIONS_DIRECTORY = "assumptions/"

QUESTION = YesNoQuestion(
    "Does this file's change make a choice that belongs to a person and leave it unrecorded? A choice is picking one way "
    "among several that would each satisfy the request: a value or default with consequences, a policy, a scope, a "
    "dependency, a new vocabulary value, a change to an existing default. It is hidden only when nothing settles it (no "
    "standard, ratified ruling, established convention, or direction quoted in the description leaves just one reasonable "
    "way, so two independent agents could choose differently) and the change neither records it as a draft Decision or "
    "as one of the Assumptions recorded in this change, nor names it in the description as awaiting a ruling.",
    true="the change makes such a choice and leaves it unrecorded",
    false="every choice is settled, directed in the description, recorded, or mechanical (wording, a refactor, a fix)",
)
OUTCOMES = {
    "true": Outcome(
        "escalation",
        "Name the choice, the other ways it could have gone and who owns it; record it as a draft Decision or as an Assumption "
        "the Change relies on, or name it in the description as awaiting a ruling",
    ),
    "false": Outcome(None),
}


def recorded_assumptions(change_set: ChangeSet) -> str:
    """The Assumptions the change records, as added, so a choice one of them records is not reported as hidden."""
    added = [
        "\n".join(text for _, text in changed.change.added)
        for changed in change_set.files
        if changed.path.startswith(ASSUMPTIONS_DIRECTORY) and changed.change.added
    ]
    return quoted("\n\n".join(added), MAXIMUM_ASSUMPTIONS_CHARACTERS) or "(none)"


def file_state(changed: ChangedFile, description: str | None, assumptions: str = "(none)") -> dict[str, object]:
    removed = "\n".join(text for _, text in changed.change.removed)
    added = "\n".join(text for _, text in changed.change.added)
    return {
        "description_of_what_was_asked": description or NO_DESCRIPTION,
        "file": changed.path,
        "change": changed.change.status,
        "removed_lines": quoted(removed, MAXIMUM_LINES_CHARACTERS) or "(none)",
        "added_lines": quoted(added, MAXIMUM_LINES_CHARACTERS) or "(none)",
        "assumptions_recorded_in_this_change": assumptions,
    }


class HiddenChoiceGuardrail:
    slug = SLUG

    def plan(self, change_set: ChangeSet, context: GuardrailContext) -> GuardrailOutput:
        out = GuardrailOutput()
        assumptions = recorded_assumptions(change_set)
        for changed in covered_files(change_set, context):
            first_line = changed.change.added[0][0] if changed.change.added else None
            probe = Probe(SLUG, "find each choice", Location(changed.path, first_line), f"the change to {changed.path}", QUESTION, OUTCOMES)
            out.subjects.append(Subject(f"{SLUG}:{changed.path}", file_state(changed, context.description, assumptions), (probe,)))
        return out

    def conclude(self, answered: Sequence[AnsweredProbe], threshold: float, change_set: ChangeSet) -> GuardrailOutput:
        return conclude_each(answered, threshold)
