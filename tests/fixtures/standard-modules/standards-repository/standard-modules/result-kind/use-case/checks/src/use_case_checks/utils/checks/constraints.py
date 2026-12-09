"""USE_CASE_CONSTRAINTS: each constraint's Constraint, Reason and Sources, once each and in that order."""

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Finding, UseCase
from use_case_checks.domain.vocabulary import CONSTRAINT_FIELDS, CONSTRAINTS


def check_constraints(use_case: UseCase) -> list[Finding]:
    findings: list[Finding] = []
    for constraint in use_case.entries(CONSTRAINTS):
        labels = [label for label in constraint.labels if label in CONSTRAINT_FIELDS]
        problems = [f"lacks {label}" for label in CONSTRAINT_FIELDS if label not in labels]
        problems.extend(f"has {label} more than once" for label in CONSTRAINT_FIELDS if labels.count(label) > 1)
        if not problems and labels != list(CONSTRAINT_FIELDS):
            problems.append(f"has its lines out of order; they run {', '.join(CONSTRAINT_FIELDS)}")
        if problems:
            findings.append(Finding(CheckCode.CONSTRAINTS, constraint.name, "; ".join(problems)))
    return findings
