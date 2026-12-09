"""USE_CASE_PARTS: every part present once, in order, never empty; the six required parts never `None.`."""

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Finding, UseCase
from use_case_checks.domain.vocabulary import PART_ORDER, PARTS_NEVER_NONE


def check_parts(use_case: UseCase) -> list[Finding]:
    findings: list[Finding] = []
    names = use_case.section_names
    for name in dict.fromkeys(names):
        if name not in PART_ORDER:
            findings.append(Finding(CheckCode.PARTS, name, "is a `##` section that is not a part"))
        elif names.count(name) > 1:
            findings.append(Finding(CheckCode.PARTS, name, "appears more than once"))
    findings.extend(Finding(CheckCode.PARTS, name, "is missing") for name in PART_ORDER if name not in names)
    furthest = -1
    for name in (name for name in dict.fromkeys(names) if name in PART_ORDER):
        position = PART_ORDER.index(name)
        if position < furthest:
            findings.append(Finding(CheckCode.PARTS, name, f"is out of order; the parts run {', '.join(PART_ORDER)}"))
        furthest = max(furthest, position)
    for part in use_case.parts:
        if part.is_empty:
            findings.append(Finding(CheckCode.PARTS, part.name, "is empty; a part with nothing to say holds `None.`"))
        elif part.holds_none and part.name in PARTS_NEVER_NONE:
            findings.append(Finding(CheckCode.PARTS, part.name, "may never hold `None.`"))
    return findings
