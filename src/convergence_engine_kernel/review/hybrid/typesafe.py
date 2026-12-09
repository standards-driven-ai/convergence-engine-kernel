"""TypeSafe's realization of `ClosedQuestionClient`: Jev over the System One HTTP API.

The only standard module that knows the provider; everything else speaks `ClosedQuestionClient`. The endpoint, the headers, the
token limits and the answer shapes are as the first engine built recorded them from the provider's documentation
(read 2026-10-25) and used them since; re-read the documentation before changing any of them. It uses the standard
library rather than the provider's SDK, whose documentation did not mention the long-context header. One call is one
attempt; retries belong to the caller (`closed_questions.call_with_retries`).
"""

import json
import math
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from convergence_engine_kernel.review.hybrid.closed_questions import (
    Answer,
    ChoiceAnswer,
    ChoiceQuestion,
    ClosedQuestionError,
    ClosedQuestionRequest,
    ClosedQuestionResult,
    Question,
    RequestTooLarge,
    TransientClosedQuestionError,
    YesNoAnswer,
)

ENDPOINT = "https://api.typesafe.ai/v1/systemone"
API_KEY_VARIABLE = "JEV_API_KEY"
MODEL_PREFIX = "jev-"
STANDARD_QUESTION_TOKENS = 32_000  # each question sees the whole state; the request limit is 64K
STANDARD_SAFE_TOKENS = STANDARD_QUESTION_TOKENS * 3 // 4  # margin for estimate error
LONG_CONTEXT_TOKENS = 262_000
CHARACTERS_PER_TOKEN = 3  # conservative: JSON and Markdown tokenize denser than prose
LONG_CONTEXT_HEADER = "TypeSafe-Danger-Zone-Long-Context"
TRANSIENT_STATUSES = frozenset({408, 409, 429, 529}) | frozenset(range(500, 600))
TIMEOUT_SECONDS = 60.0

Transport = Callable[[str, bytes, Mapping[str, str], float], tuple[int, bytes]]


def question_payload(question: Question) -> dict[str, object]:
    if isinstance(question, ChoiceQuestion):
        return {"type": "choice", "instructions": question.instructions, "criteria": dict(question.criteria)}
    criteria = {key: value for key, value in (("true", question.true), ("false", question.false)) if value is not None}
    return {"type": "noul", "instructions": question.instructions, **({"criteria": criteria} if criteria else {})}


def request_payload(request: ClosedQuestionRequest, model: str) -> dict[str, object]:
    return {
        "model": model,
        "state": request.state,
        "questions": {key: question_payload(question) for key, question in request.questions.items()},
    }


def estimated_tokens(payload: dict[str, object]) -> int:
    return math.ceil(len(json.dumps(payload)) / CHARACTERS_PER_TOKEN)


def request_headers(api_key: str, tokens: int, long_context_allowed: bool) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    if tokens > LONG_CONTEXT_TOKENS:
        raise RequestTooLarge(f"about {tokens} tokens exceeds the {LONG_CONTEXT_TOKENS}-token long context")
    if tokens > STANDARD_SAFE_TOKENS:
        if not long_context_allowed:
            raise RequestTooLarge(f"about {tokens} tokens needs long context, which is not allowed here")
        headers[LONG_CONTEXT_HEADER] = "true"
    return headers


def parse_answer(raw: Mapping[str, object]) -> Answer:
    kind = raw.get("type")
    if kind == "choice":
        probabilities = raw.get("probabilities")
        return ChoiceAnswer(
            choice=str(raw["choice"]),
            confidence=float(str(raw["confidence"])),
            probabilities={str(key): float(str(value)) for key, value in probabilities.items()} if isinstance(probabilities, dict) else {},
        )
    if kind == "noul":
        return YesNoAnswer(probability=float(str(raw["noul"])))
    raise ClosedQuestionError(f"unexpected answer type {kind!r}")


def parse_response(body: bytes, asked: Mapping[str, Question]) -> tuple[str, dict[str, Answer], int, int]:
    data = json.loads(body)
    answers_raw = data.get("answers", {})
    missing = [key for key in asked if key not in answers_raw]
    if missing:
        raise ClosedQuestionError(f"response lacks answers for {', '.join(missing)}")
    usage = data.get("usage", {})
    answers = {key: parse_answer(answers_raw[key]) for key in asked}
    return str(data.get("model", "")), answers, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))


def http_post(url: str, body: bytes, headers: Mapping[str, str], timeout: float) -> tuple[int, bytes]:
    request = urllib.request.Request(url, data=body, headers=dict(headers), method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), bytes(response.read())
    except urllib.error.HTTPError as error:
        return int(error.code), bytes(error.read())
    except (urllib.error.URLError, TimeoutError) as error:
        raise TransientClosedQuestionError(f"connection failed: {error}") from error


@dataclass
class TypeSafeClient:
    api_key: str
    model: str
    long_context_allowed: bool = True
    endpoint: str = ENDPOINT
    transport: Transport = http_post
    clock: Callable[[], float] = field(default=time.monotonic)

    def answer(self, request: ClosedQuestionRequest) -> ClosedQuestionResult:
        payload = request_payload(request, self.model)
        headers = request_headers(self.api_key, estimated_tokens(payload), self.long_context_allowed)
        started = self.clock()
        status, body = self.transport(self.endpoint, json.dumps(payload).encode("utf-8"), headers, TIMEOUT_SECONDS)
        seconds = self.clock() - started
        if status in TRANSIENT_STATUSES:
            raise TransientClosedQuestionError(f"status {status}")
        if status != 200:
            # Error bodies are the provider's text, not ours: kept short.
            raise ClosedQuestionError(f"status {status}: {body[:300].decode('utf-8', 'replace')}")
        model, answers, input_tokens, output_tokens = parse_response(body, request.questions)
        return ClosedQuestionResult(model, answers, input_tokens, output_tokens, seconds, LONG_CONTEXT_HEADER in headers)


def serves(model: str) -> bool:
    return model.startswith(MODEL_PREFIX)


def build_client(api_key: str, model: str) -> TypeSafeClient:
    return TypeSafeClient(api_key, model)
