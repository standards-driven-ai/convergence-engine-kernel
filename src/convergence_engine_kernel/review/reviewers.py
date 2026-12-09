"""The harness-neutral definitions that run the battery, written from the guardrail records: one agent definition per
reviewer and the review-battery skill (`harness/definitions.py`). The guardrail records stay their owners; these
files are regenerated, and `engine-harness install` renders them for each harness."""

from dataclasses import dataclass
from string import Template

from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.harness.definitions import AGENT_DEFINITIONS, SKILL_DEFINITIONS
from convergence_engine_kernel.markdown import demote_headings, section_text
from convergence_engine_kernel.review.config import AgentModels
from convergence_engine_kernel.review.guardrails import Guardrail

AGENTS_DIRECTORY = str(AGENT_DEFINITIONS)
SKILL_PATH = f"{SKILL_DEFINITIONS}/review-battery.md"
AGENT_PREFIX = "guard-"
GENERATED_MARKER = "<!-- Written by `engine-review write-reviewers`"
BLIND_READERS = ("reader-a", "reader-b")
CHECKLIST = "checklist"
BLIND_READING = "blind-reading"
READER_INSTRUCTIONS = "Reader Instructions"


@dataclass(frozen=True)
class ReviewerTemplates:
    checklist_reviewer: str
    blind_reader: str
    skill: str


@dataclass(frozen=True)
class PlannedFile:
    path: str  # relative to the repository root
    text: str


def agent_names(guardrail: Guardrail) -> tuple[str, ...]:
    if guardrail.review_pass == BLIND_READING:
        return tuple(f"{AGENT_PREFIX}{guardrail.slug}-{reader}" for reader in BLIND_READERS)
    return (f"{AGENT_PREFIX}{guardrail.slug}",)


def _render(template: str, values: dict[str, str]) -> str:
    try:
        return Template(template).substitute(values)
    except (KeyError, ValueError) as error:
        raise MalformedRecord(f"a reviewer template has a placeholder with no value: {error}") from error


def _harness_models(models: AgentModels, agent_name: str) -> str:
    """The front-matter line pinning the reviewer to each harness's own model there; empty when none is set."""
    pinned = [(harness, models.harness_model_of(harness, agent_name)) for harness in models.harnesses()]
    pairs = ", ".join(f"{harness}: {name}" for harness, name in pinned if name is not None)
    return f"\nharness_models: {{{pairs}}}" if pairs else ""


def _checklist_reviewer(guardrail: Guardrail, name: str, models: AgentModels, templates: ReviewerTemplates, findings_contract: str) -> str:
    return _render(
        templates.checklist_reviewer,
        {
            "agent_name": name,
            "model": models.model_of(name) + _harness_models(models, name),
            "guardrail_slug": guardrail.slug,
            "guardrail_title": guardrail.title,
            "guardrail_body": demote_headings(guardrail.body, 1),
            "findings_contract": demote_headings(findings_contract, 1),
        },
    )


def _blind_reader(guardrail: Guardrail, name: str, models: AgentModels, templates: ReviewerTemplates) -> str:
    instructions = section_text(guardrail.body, READER_INSTRUCTIONS, 2)
    if not instructions:
        raise MalformedRecord(f"guardrail:{guardrail.slug} is a {BLIND_READING} guardrail without a `## {READER_INSTRUCTIONS}` section")
    return _render(
        templates.blind_reader,
        {
            "agent_name": name,
            "model": models.model_of(name) + _harness_models(models, name),
            "guardrail_slug": guardrail.slug,
            "reader_instructions": instructions,
        },
    )


def plan_reviewer_files(
    guardrails: list[Guardrail], models: AgentModels, templates: ReviewerTemplates, findings_contract: str
) -> list[PlannedFile]:
    """Every agent definition the selected guardrails need, and the skill. Refuses models it cannot honour."""
    names = {name for guardrail in guardrails for name in agent_names(guardrail)}
    named = set(models.by_agent).union(*(set(by_reviewer) for by_reviewer in models.by_agent_in_harness.values()))
    unknown = sorted(named - names)
    if unknown:
        raise MalformedRecord(f"agent_models names agents no selected guardrail has: {', '.join(unknown)}")
    planned: list[PlannedFile] = []
    for guardrail in sorted(guardrails, key=lambda each: each.slug):
        if guardrail.review_pass == BLIND_READING:
            readers = agent_names(guardrail)
            for harness in (None, *models.harnesses()):
                reader_models = [
                    models.model_of(name) if harness is None else models.harness_model_of(harness, name) or models.model_of(name)
                    for name in readers
                ]
                if len(set(reader_models)) != len(reader_models):
                    where = "agent_models.by_agent" if harness is None else f"agent_models.by_agent_in_harness.{harness}"
                    raise MalformedRecord(f"guardrail:{guardrail.slug}'s readers must each run on a different model ({where})")
            planned += [
                PlannedFile(f"{AGENTS_DIRECTORY}/{name}.md", _blind_reader(guardrail, name, models, templates))
                for name in agent_names(guardrail)
            ]
        elif guardrail.review_pass == CHECKLIST:
            name = agent_names(guardrail)[0]
            text = _checklist_reviewer(guardrail, name, models, templates, findings_contract)
            planned.append(PlannedFile(f"{AGENTS_DIRECTORY}/{name}.md", text))
        else:
            raise MalformedRecord(f"guardrail:{guardrail.slug} has an unknown review_pass `{guardrail.review_pass}`")
    planned.append(PlannedFile(SKILL_PATH, templates.skill))
    return planned


def is_generated(text: str) -> bool:
    return GENERATED_MARKER in text
