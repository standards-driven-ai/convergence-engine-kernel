"""Answering a standard module's closed questions: the closed-question service where it is available and permitted, and
everything else owed to each check's review agent in the session, never passed.

Every standard module check declares a review-agent form beside its question, so no group needs the service or an account
with credits for it: a check always runs. An answer below the confidence threshold, a failed request, a request
withheld for carrying a personal detail, and a repository whose content may not be sent are all owed to the check's
review agent, a subagent of the session; nothing is answered by a model run headless.
"""

from dataclasses import dataclass, field

from convergence_engine_kernel.modules.closed_question_providers import ClosedQuestionPlan, ModuleClosedQuestion, PlannedItem, SettledAnswer
from convergence_engine_kernel.review.config import ClosedQuestionSettings
from convergence_engine_kernel.review.hybrid.closed_questions import (
    ClosedQuestionClient,
    ClosedQuestionError,
    RetryPolicy,
    YesNoQuestion,
)
from convergence_engine_kernel.review.hybrid.disclosure import carries_personal_detail, sent_strings
from convergence_engine_kernel.review.hybrid.findings import Location, Probe, decided_option
from convergence_engine_kernel.review.hybrid.run import Asked, ask_all, closed_question_request
from convergence_engine_kernel.review.hybrid.subjects import Subject, merge_subjects, split_subject

WITHHELD_FROM_SERVICE = "withheld from the closed-question service: the request carries a personal detail"


@dataclass(frozen=True)
class OwedItem:
    """An item no route answered: owed to a review agent in the session, never a pass."""

    item: PlannedItem
    reason: str


@dataclass(frozen=True)
class ServiceRoute:
    client: ClosedQuestionClient
    settings: ClosedQuestionSettings
    personal_details: tuple[str, ...]
    retry: RetryPolicy = field(default_factory=RetryPolicy)


@dataclass
class ModuleQuestionRun:
    settled: list[SettledAnswer] = field(default_factory=list)
    owed: list[OwedItem] = field(default_factory=list)
    by_service: int = 0
    requests: int = 0
    failed_requests: int = 0
    withheld_requests: int = 0
    input_tokens: int = 0


def yes_no_question(check: ModuleClosedQuestion) -> YesNoQuestion:
    return YesNoQuestion(check.question, check.yes, check.no)


def _subjects(plan: ClosedQuestionPlan) -> tuple[list[Subject], dict[int, PlannedItem]]:
    """One subject per item; items asked against the same text in the same document share one request."""
    subjects = []
    items_by_probe: dict[int, PlannedItem] = {}
    for item in plan.items:
        probe = Probe(
            plan.provider_slug,
            item.check_id,
            Location(item.path, section=item.at),
            item.item,
            yes_no_question(plan.checks[item.check_id]),
            {},
        )
        items_by_probe[id(probe)] = item
        subjects.append(Subject(f"{item.path}\n{item.state}", {"record": item.path, "text": item.state}, (probe,)))
    return merge_subjects(subjects), items_by_probe


def answer_by_service(plan: ClosedQuestionPlan, route: ServiceRoute, run: ModuleQuestionRun) -> list[OwedItem]:
    """Ask every item; return those the service left for a review agent, each with why."""
    subjects, items_by_probe = _subjects(plan)
    left: list[OwedItem] = []
    asked: list[Asked] = []
    for subject in subjects:
        if carries_personal_detail(sent_strings(closed_question_request(subject)), route.personal_details):
            run.withheld_requests += 1
            left += [OwedItem(items_by_probe[id(probe)], WITHHELD_FROM_SERVICE) for probe in subject.probes]
            continue
        asked += [
            Asked(part, closed_question_request(part)) for part in split_subject(subject, route.settings.maximum_questions_per_request)
        ]
    threshold = route.settings.threshold(plan.provider_slug)
    for one, outcome in ask_all(route.client, asked, route.settings.maximum_parallel_requests, route.retry):
        if isinstance(outcome, ClosedQuestionError):
            run.failed_requests += 1
            left += [OwedItem(items_by_probe[id(probe)], f"the closed-question request failed: {outcome}") for probe in one.subject.probes]
            continue
        run.requests += 1
        run.input_tokens += outcome.input_tokens
        for index, probe in enumerate(one.subject.probes):
            option, confidence = decided_option(outcome.answers[f"q{index}"], threshold)
            item = items_by_probe[id(probe)]
            if option is None:
                left.append(OwedItem(item, f"uncertain ({confidence:.2f} < {threshold})"))
            else:
                run.by_service += 1
                run.settled.append(SettledAnswer(item, option == "true", item.item or item.state))
    return left


def review_agent_instructions(check: ModuleClosedQuestion) -> str:
    """The check's review-agent form: the same question, what each answer covers, and how the agent answers it."""
    return "\n".join(
        [
            f"You are the review agent for the closed-question guardrail {check.check_id}. Answer one question, yes or no, of each item.",
            "",
            f"Question: {check.question}",
            f"Yes covers: {check.yes}",
            f"No covers: {check.no}",
            "",
            check.review_agent_instructions,
            "",
            'Reply with one JSON object per line and nothing else, one for every item: {"item": <its number>, "answer": "yes" or "no", '
            '"passage": "<the passage that decided it>"}.',
        ]
    )


def answer_module_questions(plan: ClosedQuestionPlan, service: ServiceRoute | str) -> ModuleQuestionRun:
    """Every planned item settled by the service or owed to its check's review agent. A service given as text is
    unavailable, and the text says why."""
    run = ModuleQuestionRun()
    run.owed = (
        answer_by_service(plan, service, run) if isinstance(service, ServiceRoute) else [OwedItem(item, service) for item in plan.items]
    )
    return run
