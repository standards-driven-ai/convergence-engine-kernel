"""Asking the framing check of the closed-question service, behind the review battery's two disclosure gates
(`review/hybrid/disclosure.py`), read from the engine's committed HEAD so the working tree cannot open them.

Whatever keeps the service from answering (no configuration, a gate, a missing key, a failed request, a withheld
message, an answer not confident either way) leaves the check to a review agent in the session, with the reason; it is
never a pass.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.git_repository import main_checkout
from convergence_engine_kernel.messages.compose import FramingAnswer
from convergence_engine_kernel.messages.framing_check import QUESTION_KEY, SERVICE, service_verdict
from convergence_engine_kernel.review.battery import disclosure_gate, read_review_config
from convergence_engine_kernel.review.hybrid.closed_questions import (
    ClosedQuestionClient,
    ClosedQuestionError,
    ClosedQuestionRequest,
    RetryPolicy,
    YesNoAnswer,
    call_with_retries,
)
from convergence_engine_kernel.review.hybrid.disclosure import carries_personal_detail, sending_refusal, sent_strings
from convergence_engine_kernel.review.hybrid.realizations import closed_question_client

WITHHELD = "the message carries a personal detail (a forbidden string), so it is not sent to the closed-question service"
COMMITTED_HEAD = "HEAD"


@dataclass(frozen=True)
class LeftToReviewAgent:
    reason: str


FramingService = Callable[[ClosedQuestionRequest, int], FramingAnswer | LeftToReviewAgent]  # (request, revision judged)
ClientFactory = Callable[[Path, str], ClosedQuestionClient]  # (main checkout, model) -> client


def unavailable_service(reason: str) -> FramingService:
    return lambda _request, _revision: LeftToReviewAgent(reason)


def service_asking(client: ClosedQuestionClient, threshold: float, personal_details: tuple[str, ...], retry: RetryPolicy) -> FramingService:
    def ask(request: ClosedQuestionRequest, revision: int) -> FramingAnswer | LeftToReviewAgent:
        if carries_personal_detail(sent_strings(request), personal_details):
            return LeftToReviewAgent(WITHHELD)
        try:
            result = call_with_retries(lambda: client.answer(request), retry)
        except ClosedQuestionError as error:
            return LeftToReviewAgent(f"the closed-question request failed: {error}")
        answer = result.answers.get(QUESTION_KEY)
        if not isinstance(answer, YesNoAnswer):
            return LeftToReviewAgent("the closed-question service gave no yes-or-no answer")
        verdict = service_verdict(answer, threshold)
        if verdict is None:
            return LeftToReviewAgent(f"the closed-question service was not confident either way (yes at {answer.probability:.2f})")
        return FramingAnswer(revision, verdict, SERVICE, result.model, result.seconds)

    return ask


def configured_framing_service(
    root: Path, client_factory: ClientFactory = closed_question_client, retry: RetryPolicy | None = None
) -> FramingService:
    """The service the engine's `review.closed_questions` configures, where both gates allow sending; otherwise a stand-in
    that leaves every check to a review agent, saying why."""
    try:
        config = read_review_config(root)
        if config.closed_questions is None:
            return unavailable_service("the engine configures no closed-question service (review.closed_questions)")
        gate = disclosure_gate(root, COMMITTED_HEAD, config)
        refusal = sending_refusal(gate)
        if refusal is not None:
            return unavailable_service(refusal)
        client = client_factory(main_checkout(root), config.closed_questions.model)
    except KernelError as error:
        return unavailable_service(f"the closed-question service is not available: {error}")
    return service_asking(client, config.closed_questions.confidence_threshold, gate.personal_details, retry or RetryPolicy())
