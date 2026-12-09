"""Closed questions: questions with fixed answer sets, answered with probabilities instead of prose.

Vendor-neutral types and the retry policy. Each provider realizes `ClosedQuestionClient` in its own standard module, and
`realizations` chooses one by model ID; nothing else names a provider.
"""

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Protocol

from convergence_engine_kernel.errors import KernelError


class ClosedQuestionError(KernelError):
    """The closed-question service failed or answered outside its contract."""


class TransientClosedQuestionError(ClosedQuestionError):
    """A failure worth retrying: a rate limit, an overload, a timeout, or a server error."""


class RequestTooLarge(ClosedQuestionError):
    """The request exceeds the context the service accepts."""


class DisclosureRefused(ClosedQuestionError):
    """The request would send content its owner has not permitted, or text carrying a personal detail."""


Criterion = str | Mapping[str, str]  # a description, or {covers, not_for, example}: what an option covers and does not


@dataclass(frozen=True)
class ChoiceQuestion:
    instructions: str
    criteria: Mapping[str, Criterion]  # option name -> when it applies; listed order is sent order


@dataclass(frozen=True)
class YesNoQuestion:
    """A yes/no question, answered with the probability of yes."""

    instructions: str
    true: Criterion | None = None
    false: Criterion | None = None


Question = ChoiceQuestion | YesNoQuestion


@dataclass(frozen=True)
class ClosedQuestionRequest:
    """One state and the questions asked about it. The state is billed once however many questions it carries."""

    state: Mapping[str, object] | str
    questions: Mapping[str, Question]


@dataclass(frozen=True)
class ChoiceAnswer:
    choice: str
    confidence: float
    probabilities: Mapping[str, float]


@dataclass(frozen=True)
class YesNoAnswer:
    probability: float  # of yes


Answer = ChoiceAnswer | YesNoAnswer


@dataclass(frozen=True)
class ClosedQuestionResult:
    model: str
    answers: Mapping[str, Answer]
    input_tokens: int
    output_tokens: int
    seconds: float
    long_context: bool


class ClosedQuestionClient(Protocol):
    model: str

    def answer(self, request: ClosedQuestionRequest) -> ClosedQuestionResult: ...


@dataclass(frozen=True)
class RetryPolicy:
    attempts: int = 4
    first_delay_seconds: float = 0.5
    sleep: Callable[[float], None] = time.sleep


def call_with_retries[T](call: Callable[[], T], policy: RetryPolicy) -> T:
    """Retry transient failures with exponential backoff; anything else propagates at once."""
    delay = policy.first_delay_seconds
    for attempt in range(1, policy.attempts + 1):
        try:
            return call()
        except TransientClosedQuestionError:
            if attempt == policy.attempts:
                raise
            policy.sleep(delay)
            delay *= 2
    raise AssertionError("unreachable")
