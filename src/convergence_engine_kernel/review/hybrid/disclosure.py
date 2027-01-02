"""What a hybrid run may send to the closed-question service.

Two gates, both fail-closed:

1. **Whose content it is.** A repository holding a lint configuration (`.engine-lint.yaml`: the kernel, an engine, a
   standards repository) that names no `workspace_identity_file` is framework content, which never holds personal data,
   and may be sent. A workspace's lint configuration names its identity file, so a workspace is never framework content.
   Any other repository is treated as a workspace, a person's or group's own content, and is sent only when its
   `.engine-review.yaml` records the owner's permission: `closed_questions.workspace_content_permitted_by`, the member's
   mark with capability `permit-workspace-content`.
2. **Personal details.** Whatever the repository, a request whose text carries a forbidden string (the committed and
   the private lists, `guideline:review-battery` § Selecting Guardrails) is withheld, and the string is never reported.
   The match is made on each string the request sends, as the service reads it, never on an escaped serialization:
   both sides are normalized (Unicode NFC, case folded, every run of whitespace one space), so a detail written with
   a non-ASCII letter, a quote, a backslash, a line break, another case or another composition is still found.

**A workspace source is never read by a model-run check** (`artifact-types/registry.md` § Source;
`decision:2027-01-02-a-source-is-marked-for-where-it-may-be-held-and-no-model-run-check-reads-a-workspace-source`): a source
in a workspace, or a source marked for a workspace (`repository: workspace` or `group`) wherever it sits, is left out of
every reviewer's diff and every closed question, whatever the owner has permitted, and is checked by the program checks
alone (lint and the forbidden strings). `is_workspace_source` reads the marking; it fails closed, taking a file that opens
with a header naming `source_uuid` it cannot read as a workspace source.

The gates' inputs are read from the **base commit** (the merge base with the target branch), so a change cannot open
the gate that reviews it, though it may close it: the lint configuration and the permission count only when the base
and the change both hold them, and the forbidden strings of both count. One the change adds is honored once merged.
"""

import re
import unicodedata
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.declarations import REPOSITORY_MARKING_FIELD, WORKSPACE_REPOSITORIES
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.lint.checks import RatificationMark
from convergence_engine_kernel.review.hybrid.closed_questions import ChoiceQuestion, ClosedQuestionRequest, YesNoQuestion

FRAMEWORK_MARKER = ".engine-lint.yaml"
SOURCE_IDENTITY_FIELD = "source_uuid"  # a source is the document whose header names its source_uuid
_SOURCE_IDENTITY_LINE = re.compile(rf"^{SOURCE_IDENTITY_FIELD}:", re.MULTILINE)


def is_workspace_source(text: str | None, in_workspace: bool) -> bool:
    """Whether a file's text is a source no model-run check may read: any source in a workspace, and one marked for a
    workspace wherever it sits. A header naming `source_uuid` that cannot be read counts as one. Pure."""
    if text is None:
        return False
    front_matter = split_front_matter(text).front_matter_text
    if front_matter is None or not _SOURCE_IDENTITY_LINE.search(front_matter):
        return False
    fields = parse_front_matter(front_matter).fields
    if fields is None:
        return True
    if not isinstance(fields.get(SOURCE_IDENTITY_FIELD), str):
        return False
    return in_workspace or fields.get(REPOSITORY_MARKING_FIELD) in WORKSPACE_REPOSITORIES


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
        f"at the base commit {gate.base_commit[:12]} this repository is not framework content (it has no {FRAMEWORK_MARKER}, or its "
        f"{FRAMEWORK_MARKER} names a workspace_identity_file), so it is treated as a workspace, and its owner has not permitted "
        "sending it: `closed_questions.workspace_content_permitted_by` is missing from its .engine-review.yaml there. A change "
        "that adds either is honored once merged, never by the run reviewing it"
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
