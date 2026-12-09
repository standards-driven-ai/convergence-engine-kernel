"""USE_CASE_DEFERRALS: each Out of Scope item's Target, Reopens when, Gap meanwhile and Sources."""

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Finding, UseCase
from use_case_checks.domain.vocabulary import DEFERRAL_FIELDS, OUT_OF_SCOPE


def check_deferrals(use_case: UseCase) -> list[Finding]:
    return [
        Finding(CheckCode.DEFERRALS, deferral.name, f"lacks {', '.join(missing)}")
        for deferral in use_case.entries(OUT_OF_SCOPE)
        if (missing := [label for label in DEFERRAL_FIELDS if label not in deferral.labels])
    ]
