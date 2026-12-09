"""USE_CASE_CRITERION_FORM: each criterion's Given, When, Then (Not), Covers and Sources lines."""

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Entry, Finding, UseCase
from use_case_checks.domain.vocabulary import (
    ACCEPTANCE_CRITERIA,
    ACCEPTANCE_FIELD_ORDER,
    ACCEPTANCE_REQUIRED_FIELDS,
    NOT,
    QUALITY_CRITERIA,
    QUALITY_REQUIRED_FIELDS,
)


def check_criterion_form(use_case: UseCase) -> list[Finding]:
    findings = [
        Finding(CheckCode.CRITERION_FORM, criterion.name, "; ".join(problems))
        for criterion in use_case.entries(ACCEPTANCE_CRITERIA)
        if (problems := _acceptance_problems(criterion))
    ]
    findings.extend(
        Finding(CheckCode.CRITERION_FORM, criterion.name, f"lacks {', '.join(missing)}")
        for criterion in use_case.entries(QUALITY_CRITERIA)
        if (missing := [label for label in QUALITY_REQUIRED_FIELDS if label not in criterion.labels])
    )
    return findings


def _acceptance_problems(criterion: Entry) -> list[str]:
    labels = criterion.labels
    problems = [f"lacks {label}" for label in ACCEPTANCE_REQUIRED_FIELDS if label not in labels]
    problems.extend(f"has {label} more than once" for label in ACCEPTANCE_REQUIRED_FIELDS if labels.count(label) > 1)
    if labels.count(NOT) > 1:
        problems.append("has more than one Not")
    known = [label for label in labels if label in ACCEPTANCE_FIELD_ORDER]
    if not problems and known != sorted(known, key=ACCEPTANCE_FIELD_ORDER.index):
        problems.append(f"has its lines out of order; they run {', '.join(ACCEPTANCE_FIELD_ORDER)}")
    return problems
