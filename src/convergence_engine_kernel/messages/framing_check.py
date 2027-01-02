"""The framing check's question, what its answerer is given, and how an answer settles it. Pure.

The question is `pattern:engine-message` § Conformance Question, and the sections given with it are parts of that
pattern's shape, their one home; `guideline:engine-messages` § The Check Before Sending says when it is asked. The check
is asked of the closed-question service where it may be sent, and otherwise owed to a review agent in the engine's own
session, which reads the same question and material (its review-agent form).
"""

from dataclasses import dataclass

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.markdown import section_text
from convergence_engine_kernel.messages.kinds import ENGINE_MESSAGE_PATTERN, SHAPE_PART_LEVEL, MessageKind
from convergence_engine_kernel.review.hybrid.closed_questions import ClosedQuestionRequest, YesNoAnswer, YesNoQuestion

CHECK_SECTION = "Conformance Question"
MATERIAL_SECTIONS = ("The Body", "What Does Not Belong")
QUESTION_KEY = "framed_to_the_standard"
MAXIMUM_REVISIONS = 2  # after this many revisions that still answer no, the message is sent with framing_check: failed
SERVICE = "service"
REVIEW_AGENT = "review-agent"
YES_COVERS = "Every fixed field of the kind is given and says what the standard asks of it, and nothing the standard excludes is present"
NO_COVERS = "A fixed field is missing, vague, or not what the standard asks of it; or the message holds something the standard excludes"


@dataclass(frozen=True)
class FramingStandard:
    question: str
    material: str  # the pattern's text the answerer judges against, for one kind


def framing_question(pattern_body: str) -> str:
    section = section_text(pattern_body, CHECK_SECTION, 2)
    quoted = [line.removeprefix(">").strip() for line in (section or "").splitlines() if line.startswith(">")]
    if not quoted:
        raise MalformedDocument(f"{ENGINE_MESSAGE_PATTERN} § {CHECK_SECTION} quotes no closed question")
    return " ".join(quoted)


def framing_standard(pattern_text: str, kind: MessageKind) -> FramingStandard:
    """The question, and the sections it is answered against: the body, this kind's fixed fields, and what does not belong."""
    body = split_front_matter(pattern_text).body
    parts = []
    for heading in MATERIAL_SECTIONS:
        text = section_text(body, heading, SHAPE_PART_LEVEL)
        if text is None:
            raise MalformedDocument(f"{ENGINE_MESSAGE_PATTERN} has no § {heading}")
        parts.append(f"## {heading}\n\n{text}")
    rows = "\n".join(
        f"- `{field.name}` ({'always' if field.always_given else 'when it applies'}"
        f"{'; one of ' + ', '.join(field.values) if field.values else ''}): {field.says}"
        for field in kind.fixed_fields
    )
    parts.insert(1, f"## Fixed Fields of `{kind.kind}`\n\n{rows}")
    return FramingStandard(framing_question(body), "\n\n".join(parts))


def framing_request(standard: FramingStandard, judged_message: str) -> ClosedQuestionRequest:
    return ClosedQuestionRequest(
        {"standard": standard.material, "message": judged_message},
        {QUESTION_KEY: YesNoQuestion(standard.question, YES_COVERS, NO_COVERS)},
    )


def review_agent_prompt(standard: FramingStandard, judged_message: str) -> str:
    """What a review agent in the session is given: the same question and material the service would see."""
    return (
        "You check one message an engine is about to send to its steward against the standard below. Judge only what "
        "the message says; do not rewrite it.\n\n"
        f"# The Standard\n\n{standard.material}\n\n# The Message\n\n```\n{judged_message}```\n\n# The Question\n\n"
        f"{standard.question}\n\nAnswer `yes` or `no` on the first line. After a `no`, name each shortfall in one line, "
        "quoting the field or passage it concerns.\n"
    )


def service_verdict(answer: YesNoAnswer, threshold: float) -> bool | None:
    """Yes or no when the service is confident enough either way; None when a review agent must answer instead."""
    if answer.probability >= threshold:
        return True
    if 1 - answer.probability >= threshold:
        return False
    return None
