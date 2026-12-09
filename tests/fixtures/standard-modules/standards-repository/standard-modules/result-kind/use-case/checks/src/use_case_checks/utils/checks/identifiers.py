"""USE_CASE_IDENTIFIERS: every heading and bullet in its form, identifiers unique, steps numbered 1 to n."""

from collections import Counter

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Finding, Step, UseCase
from use_case_checks.domain.vocabulary import ENTRY_HEADINGS, MAIN_FLOW


def check_identifiers(use_case: UseCase) -> list[Finding]:
    findings: list[Finding] = []
    for part in use_case.parts:
        findings.extend(
            Finding(CheckCode.IDENTIFIERS, part.name, f"`{line.strip()}` is not in the part's form") for line in part.unformed_lines
        )
        findings.extend(
            Finding(CheckCode.IDENTIFIERS, part.name, f"`### {entry.heading}` is not of the form `{ENTRY_HEADINGS[part.name][1]}`")
            for entry in part.entries
            if entry.identifier is None
        )
    if not _numbered_one_to_n(use_case.main_steps):
        findings.append(Finding(CheckCode.IDENTIFIERS, MAIN_FLOW, "steps are not numbered 1 to n without gaps"))
    findings.extend(
        Finding(CheckCode.IDENTIFIERS, flow.name, "steps are not numbered 1 to n without gaps")
        for flow in use_case.flows
        if not _numbered_one_to_n(flow.steps)
    )
    identifiers = Counter(
        identifier
        for part in use_case.parts
        for identifier in [bullet.identifier for bullet in part.bullets] + [entry.identifier for entry in part.entries]
        if identifier
    )
    findings.extend(Finding(CheckCode.IDENTIFIERS, identifier, "repeats") for identifier, count in identifiers.items() if count > 1)
    return findings


def _numbered_one_to_n(steps: tuple[Step, ...]) -> bool:
    return [step.number for step in steps] == list(range(1, len(steps) + 1))
