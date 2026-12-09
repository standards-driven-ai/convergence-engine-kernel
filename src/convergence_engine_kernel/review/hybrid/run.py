"""Run the hybrid guardrails over a change: plan, ask in bundled parallel requests, conclude per guardrail.

The use-case: the only place retries and concurrency are managed.
"""

import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from decimal import Decimal

from convergence_engine_kernel.review.config import ClosedQuestionSettings
from convergence_engine_kernel.review.hybrid.closed_questions import (
    ClosedQuestionClient,
    ClosedQuestionError,
    ClosedQuestionRequest,
    ClosedQuestionResult,
    RetryPolicy,
    call_with_retries,
)
from convergence_engine_kernel.review.hybrid.disclosure import carries_personal_detail, sent_strings
from convergence_engine_kernel.review.hybrid.findings import (
    AnsweredProbe,
    Finding,
    Probe,
    ReviewItem,
    Unsettled,
    averaged,
    is_uncertain,
    reversed_options,
)
from convergence_engine_kernel.review.hybrid.guardrails import GuardrailContext, HybridGuardrail
from convergence_engine_kernel.review.hybrid.subjects import Subject, merge_subjects, split_subject
from convergence_engine_kernel.review.selection import ChangeSet

WITHHELD_REASON = "withheld: carries a personal detail; review it without the closed-question service"


@dataclass(frozen=True)
class RequestRecord:
    subject: str
    questions: int
    input_tokens: int
    seconds: float
    long_context: bool


@dataclass
class HybridRun:
    model: str
    guardrails: list[str]
    findings: list[Finding] = field(default_factory=list)
    review: list[ReviewItem] = field(default_factory=list)
    unsettled: list[Unsettled] = field(default_factory=list)
    requests: list[RequestRecord] = field(default_factory=list)
    withheld: int = 0
    failed: int = 0
    output_tokens: int = 0
    seconds: float = 0.0

    @property
    def input_tokens(self) -> int:
        return sum(request.input_tokens for request in self.requests)

    @property
    def questions(self) -> int:
        return sum(request.questions for request in self.requests)

    def cost(self, price_per_million: Decimal) -> Decimal:
        return Decimal(self.input_tokens) * price_per_million / Decimal(1_000_000)


@dataclass(frozen=True)
class Asked:
    subject: Subject
    request: ClosedQuestionRequest


Answered = list[tuple[Subject, list[AnsweredProbe]]]


def closed_question_request(subject: Subject) -> ClosedQuestionRequest:
    return ClosedQuestionRequest(state=subject.state, questions={f"q{index}": probe.question for index, probe in enumerate(subject.probes)})


def withheld_items(subject: Subject, reason: str) -> list[ReviewItem]:
    return [ReviewItem(probe.guardrail, probe.check, probe.location, probe.item, reason) for probe in subject.probes]


def ask_all(
    client: ClosedQuestionClient, asked: list[Asked], parallel: int, retry: RetryPolicy
) -> list[tuple[Asked, ClosedQuestionResult | ClosedQuestionError]]:
    def ask(one: Asked) -> tuple[Asked, ClosedQuestionResult | ClosedQuestionError]:
        try:
            return one, call_with_retries(lambda: client.answer(one.request), retry)
        except ClosedQuestionError as error:
            return one, error

    with ThreadPoolExecutor(max_workers=parallel) as pool:
        return list(pool.map(ask, asked))


def collect(run: HybridRun, results: list[tuple[Asked, ClosedQuestionResult | ClosedQuestionError]]) -> Answered:
    """Answers by subject; a failed request's probes go to the guardrail's agent."""
    out: Answered = []
    for asked, outcome in results:
        if isinstance(outcome, ClosedQuestionError):
            run.failed += 1
            run.review += withheld_items(asked.subject, f"closed question failed: {outcome}")
            continue
        subject = asked.subject
        run.requests.append(RequestRecord(subject.key, len(subject.probes), outcome.input_tokens, outcome.seconds, outcome.long_context))
        run.output_tokens += outcome.output_tokens
        out.append((subject, [AnsweredProbe(probe, outcome.answers[f"q{index}"]) for index, probe in enumerate(subject.probes)]))
    return out


def probe_identity(probe: Probe) -> tuple[str, str, str, int | None, str]:
    return (probe.guardrail, probe.check, probe.location.path, probe.location.line, probe.item)


def reask_with_options_reversed(
    run: HybridRun, first: Answered, client: ClosedQuestionClient, closed_questions: ClosedQuestionSettings, retry: RetryPolicy
) -> Answered:
    """Ask each uncertain question again, options reversed, against the same state, and average the two answers."""
    again: list[Asked] = []
    for subject, answers in first:
        unsure = [answer.probe for answer in answers if is_uncertain(answer, closed_questions.threshold(answer.probe.guardrail))]
        if unsure:
            reversed_probes = tuple(
                Probe(probe.guardrail, probe.check, probe.location, probe.item, reversed_options(probe.question), probe.outcomes)
                for probe in unsure
            )
            part = Subject(f"{subject.key}#second", subject.state, reversed_probes)
            again.append(Asked(part, closed_question_request(part)))
    seconds = {
        probe_identity(answer.probe): answer.answer
        for _, answers in collect(run, ask_all(client, again, closed_questions.maximum_parallel_requests, retry))
        for answer in answers
    }
    return [
        (
            subject,
            [
                AnsweredProbe(answer.probe, averaged(answer.answer, seconds[probe_identity(answer.probe)]))
                if probe_identity(answer.probe) in seconds
                else answer
                for answer in answers
            ],
        )
        for subject, answers in first
    ]


def run_hybrid(
    change_set: ChangeSet,
    guardrails: Mapping[str, HybridGuardrail],
    covered_paths: Mapping[str, frozenset[str]],
    description: str | None,
    client: ClosedQuestionClient,
    closed_questions: ClosedQuestionSettings,
    personal_details: list[str],
    retry: RetryPolicy | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> HybridRun:
    """Every check in `covered_paths` (slug -> the changed paths its surfaces cover) over the change."""
    retry = retry or RetryPolicy()
    started = clock()
    run = HybridRun(client.model, sorted(covered_paths))
    subjects: list[Subject] = []
    for slug in run.guardrails:
        plan = guardrails[slug].plan(change_set, GuardrailContext(covered_paths[slug], description))
        subjects += plan.subjects
        run.findings += plan.findings
        run.review += plan.review

    asked: list[Asked] = []
    for subject in merge_subjects(subjects):
        # Checked on the whole subject: every part it splits into, and every re-ask, sends a subset of these strings.
        if carries_personal_detail(sent_strings(closed_question_request(subject)), personal_details):
            run.withheld += 1
            run.review += withheld_items(subject, WITHHELD_REASON)
            continue
        asked += [
            Asked(part, closed_question_request(part)) for part in split_subject(subject, closed_questions.maximum_questions_per_request)
        ]

    first = collect(run, ask_all(client, asked, closed_questions.maximum_parallel_requests, retry))
    if closed_questions.reask_with_options_reversed:
        first = reask_with_options_reversed(run, first, client, closed_questions, retry)
    answered: dict[str, list[AnsweredProbe]] = {slug: [] for slug in run.guardrails}
    for _, probe_answers in first:
        for answer in probe_answers:
            answered[answer.probe.guardrail].append(answer)

    for slug in run.guardrails:
        conclusion = guardrails[slug].conclude(answered[slug], closed_questions.threshold(slug), change_set)
        run.findings += conclusion.findings
        run.review += conclusion.review
        run.unsettled += conclusion.unsettled
    run.seconds = clock() - started
    return run
