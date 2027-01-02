"""USE_CASE_SOURCES: every statement tagged with listed sources; every source typed, located and cited."""

import re

from use_case_checks.domain.check_codes import CheckCode
from use_case_checks.domain.model import Finding, SourceTags, UseCase
from use_case_checks.domain.vocabulary import (
    ACCEPTANCE_CRITERIA,
    ACTOR,
    ASSUMPTIONS,
    CONSTRAINTS,
    GOAL,
    OUT_OF_SCOPE,
    PRECONDITIONS,
    QUALITY_CRITERIA,
    SOURCE_TAG,
    SOURCE_TYPES,
    SOURCES,
    SOURCES_FIELD,
    TRIGGERS,
)

SOURCE_ENTRY = re.compile(r"^(?P<type>[a-z-]+): (?P<locator>\S.*)$")
_UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
# definition.md § Sources: a document UUID, a reference object, a URL, a repository path, or the member's statement.
PERMITTED_LOCATORS = (
    re.compile(rf"`{_UUID}`"),
    re.compile(rf"^\{{document_kind: [a-z_]+, document_uuid: {_UUID}, document_title: \".+\"(?:, (?:part|section): .+)?\}}$"),
    re.compile(r"https?://\S+"),
    re.compile(r"`[\w.-]*[/.][\w./-]*`"),
    re.compile(r"^the member's statement of \d{4}-\d{2}-\d{2} \S.*$"),
)
TAGGED_STATEMENT_PARTS = (ASSUMPTIONS, PRECONDITIONS, TRIGGERS)
SOURCED_ENTRY_PARTS = (ACCEPTANCE_CRITERIA, QUALITY_CRITERIA, CONSTRAINTS, OUT_OF_SCOPE)


def check_sources(use_case: UseCase) -> list[Finding]:
    statements = _tagged_statements(use_case)
    listed = _listed_sources(use_case)
    findings: list[Finding] = []
    cited: set[str] = set()
    for at, tags in statements:
        if tags is None:
            findings.append(Finding(CheckCode.SOURCES, at, "names no source"))
            continue
        for tag in tags:
            cited.add(tag)
            if not SOURCE_TAG.match(tag):
                findings.append(Finding(CheckCode.SOURCES, at, f"cites `{tag}`, which is not a source tag"))
            elif tag not in listed:
                findings.append(Finding(CheckCode.SOURCES, at, f"cites {tag}, which is not listed under Sources"))
    for identifier, text in listed.items():
        findings.extend(Finding(CheckCode.SOURCES, identifier, problem) for problem in _source_problems(text))
        if identifier not in cited:
            findings.append(Finding(CheckCode.SOURCES, identifier, "is never cited"))
    return findings


def _tagged_statements(use_case: UseCase) -> list[tuple[str, SourceTags | None]]:
    """Each statement's identifier, or its part's name, with its source tags; None where it ends with none."""
    statements: list[tuple[str, SourceTags | None]] = [
        (part.name, part.closing_tags) for name in (GOAL, ACTOR) if (part := use_case.part(name)) and not part.holds_none
    ]
    statements.extend(
        (bullet.identifier or part.name, bullet.source_tags)
        for name in TAGGED_STATEMENT_PARTS
        if (part := use_case.part(name))
        for bullet in part.bullets
    )
    statements.extend((f"step {step.number}", step.source_tags) for step in use_case.main_steps)
    statements.extend((f"{flow.name} step {step.number}", step.source_tags) for flow in use_case.flows for step in flow.steps)
    statements.extend(
        (entry.name, tuple(tag.strip() for tag in value.split(",")))
        for entry in use_case.entries(*SOURCED_ENTRY_PARTS)
        for value in entry.values_of(SOURCES_FIELD)
    )
    return statements


def _listed_sources(use_case: UseCase) -> dict[str, str]:
    sources = use_case.part(SOURCES)
    return {bullet.identifier: bullet.text for bullet in sources.bullets if bullet.identifier} if sources else {}


def _source_problems(text: str) -> list[str]:
    entry = SOURCE_ENTRY.match(text)
    if entry is None:
        return ["is not of the form `{type}: {locator}`"]
    problems = []
    if entry.group("type") not in SOURCE_TYPES:
        problems.append(f"has type `{entry.group('type')}`, not one of {', '.join(SOURCE_TYPES)}")
    if not any(locator.search(entry.group("locator")) for locator in PERMITTED_LOCATORS):
        problems.append("has no locator of a permitted form")
    return problems
