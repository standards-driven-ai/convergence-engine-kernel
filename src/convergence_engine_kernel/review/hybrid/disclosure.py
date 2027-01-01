"""What a hybrid run may send to the closed-question service.

Two gates, both fail-closed:

1. **Whose content it is.** An official repository (the kernel, an engine, the standards repository): one holding
   `.engine-settings/` that members and grants do not govern, so neither a workspace nor naming one
   (`guideline:members-and-grants` § Where Members and Grants Are Read, 1). Its content is framework content, which
   never holds personal data, and may be sent. Any other repository
   is treated as a workspace, a person's or group's own content, and is sent only when its owner has turned on
   `repository.workspace_content_permitted`, set as `{value: true, enabled_by: mark}` with the mark of a member whose
   grant holds `permit-workspace-content`.
2. **Personal details.** Whatever the repository, a request whose text carries a forbidden string (the committed and
   the private lists, `guideline:review-battery` § Selecting Guardrails) is withheld, and the string is never reported.
   The match is made on each string the request sends, as the service reads it, never on an escaped serialization:
   both sides are normalized (Unicode NFC, case folded, every run of whitespace one space), so a detail written with
   a non-ASCII letter, a quote, a backslash, a line break, another case or another composition is still found.

The gates' inputs are read from the **base commit** (the merge base with the target branch), so a change cannot open
the gate that reviews it, though it may close it: the settings directory and the permission count only when the base
and the change both hold them, and the forbidden strings of both count. One the change adds is honored once merged.
"""

import unicodedata
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.ratification_marks import RatificationMark
from convergence_engine_kernel.review.hybrid.closed_questions import ChoiceQuestion, ClosedQuestionRequest, YesNoQuestion
from convergence_engine_kernel.settings.resolution import SETTINGS_DIRECTORY

FRAMEWORK_MARKER = SETTINGS_DIRECTORY  # held by an official repository, which members and grants do not govern


@dataclass(frozen=True)
class DisclosureGate:
    """The gates' inputs: what the base commit holds, narrowed by the change (see the standard module docstring), and the local list."""

    base_commit: str
    is_framework_repository: bool
    workspace_content_permitted_by: RatificationMark | None
    personal_details: tuple[str, ...]  # as listed; matched normalized


def sending_refusal(gate: DisclosureGate) -> str | None:
    """Why nothing from this repository may be sent, or None when it may."""
    if gate.is_framework_repository or gate.workspace_content_permitted_by is not None:
        return None
    return (
        f"at the base commit {gate.base_commit[:12]} this repository is not framework content (it has no {FRAMEWORK_MARKER}/, "
        "or members and grants govern it: it is a workspace or names one), so it is treated as a workspace, and its owner has "
        "not permitted sending it: `repository.workspace_content_permitted` is not turned on there. A change that turns it on "
        "is honored once merged, never by the run reviewing it"
    )


def normalized(text: str) -> str:
    """The form a detail and a sent string are compared in: NFC, case folded (NFC again, as folding can decompose), whitespace collapsed."""
    folded = unicodedata.normalize("NFC", unicodedata.normalize("NFC", text).casefold())
    return " ".join(folded.split())


def _strings_in(value: object) -> Iterator[str]:
    """Every string a value sends: mapping keys and values and sequence items, depth first; any other scalar as its text."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for key, item in value.items():
            yield from _strings_in(key)
            yield from _strings_in(item)
    elif isinstance(value, list | tuple | set | frozenset):
        for item in value:
            yield from _strings_in(item)
    elif value is not None:
        yield str(value)


def sent_strings(request: ClosedQuestionRequest) -> Iterator[str]:
    """Each string the request sends: the state's, and each question's instructions and options."""
    yield from _strings_in(request.state)
    for key, question in request.questions.items():
        yield key
        yield question.instructions
        if isinstance(question, ChoiceQuestion):
            yield from _strings_in(question.criteria)
        elif isinstance(question, YesNoQuestion):
            yield from _strings_in(question.true)
            yield from _strings_in(question.false)


def carries_personal_detail(sent: Iterable[str], personal_details: Iterable[str]) -> bool:
    """Whether any sent string carries any detail, both normalized; the details are given as listed."""
    details = [normalized(detail) for detail in personal_details]
    return any(detail in normalized(text) for text in sent for detail in details)
