"""USE_CASE_OPEN_QUESTIONS: each question's Affects and Settles it; none blocking on a confirmed use case."""

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Entry, Finding, UseCase
from use_case_checks.domain.vocabulary import AFFECTABLE_PARTS, AFFECTS, AFFECTS_NOTHING, OPEN_QUESTIONS, QUESTION_FIELDS


def check_open_questions(use_case: UseCase) -> list[Finding]:
    questions = {question.identifier for question in use_case.entries(OPEN_QUESTIONS)}
    affectable = (use_case.citeable_identifiers() - questions) | set(AFFECTABLE_PARTS)
    findings: list[Finding] = []
    for question in use_case.entries(OPEN_QUESTIONS):
        missing = [label for label in QUESTION_FIELDS if label not in question.labels]
        if missing:
            findings.append(Finding(CheckCode.OPEN_QUESTIONS, question.name, f"lacks {', '.join(missing)}"))
        affected = _affected(question)
        if affected and AFFECTS_NOTHING in affected and len(affected) > 1:
            findings.append(Finding(CheckCode.OPEN_QUESTIONS, question.name, "Affects holds `None` beside other entries"))
        findings.extend(
            Finding(CheckCode.OPEN_QUESTIONS, question.name, f"Affects names `{entry}`, which is no part or identifier of this use case")
            for entry in affected
            if entry != AFFECTS_NOTHING and entry not in affectable
        )
        if use_case.header.is_confirmed and affected and affected != [AFFECTS_NOTHING]:
            findings.append(Finding(CheckCode.OPEN_QUESTIONS, question.name, "affects the use case, which carries the confirmation mark"))
    return findings


def _affected(question: Entry) -> list[str]:
    return [entry.strip() for value in question.values_of(AFFECTS) for entry in value.split(",") if entry.strip()]
