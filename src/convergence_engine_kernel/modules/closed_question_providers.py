"""Running a standard module's closed-question provider: its planner and its conclusion, Python inside the standard module.

Closed-question provider API version 1. The manifest names two entry points, each `package.module:function` imported
from the provider's `python_path`:

    def plan(root: str, module_root: str, document_paths: list[str]) -> dict
    def conclude(root: str, module_root: str, decided: list[dict]) -> list[tuple[str, str, str]]

`plan` returns plain data: `checks`, each `{check_id, question, yes, no, review_agent_instructions}` (the yes-or-no
question, what each answer covers, and what a review agent does to answer it: the check's review-agent form);
`items`, each `{check_id, path, at, item, state}` (one question about one item: where it is, what is judged, and the
text it is asked against); and `findings`, `(check_id, path, message)` settled without a question. `conclude` receives
the answers the kernel settled, each `{check_id, path, at, answer, passage}` with `answer` `yes` or `no` and `passage`
the passage that decided it, and returns findings, each quoting its passage.
Every check ID is one the provider declares. Like a check provider, it is code in a standard module, imports only the standard
library, the kernel's dependencies and what is under its `python_path`, and fails loudly outside this contract.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.errors import CheckProviderFailed
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.modules.manifest import ClosedQuestionProviderDeclaration
from convergence_engine_kernel.modules.providers import call_entry_point, findings_reported

CHECK_KEYS = ("check_id", "question", "yes", "no", "review_agent_instructions")
ITEM_KEYS = ("check_id", "path", "at", "item", "state")
YES = "yes"
NO = "no"


@dataclass(frozen=True)
class ModuleClosedQuestion:
    check_id: str
    question: str
    yes: str  # what a yes covers
    no: str  # what a no covers
    review_agent_instructions: str


@dataclass(frozen=True)
class PlannedItem:
    check_id: str
    path: str
    at: str
    item: str
    state: str


@dataclass(frozen=True)
class ClosedQuestionPlan:
    provider_slug: str
    checks: Mapping[str, ModuleClosedQuestion]
    items: tuple[PlannedItem, ...]
    findings: tuple[Finding, ...]


@dataclass(frozen=True)
class SettledAnswer:
    item: PlannedItem
    is_yes: bool
    passage: str  # the passage that decided it: the agent's quotation, or the item the service judged


def _strings(provider_slug: str, what: str, entry: Any, keys: Sequence[str], may_be_empty: frozenset[str] = frozenset()) -> dict[str, str]:
    """`entry` as exactly `keys`, each a string, none empty except those that may be."""
    if not (
        isinstance(entry, Mapping)
        and set(entry) == set(keys)
        and all(isinstance(entry[key], str) and (entry[key] or key in may_be_empty) for key in keys)
    ):
        raise CheckProviderFailed(
            f"the closed-question provider {provider_slug} planned {what} {entry!r}, not {{{', '.join(keys)}}} as text"
        )
    return {key: entry[key] for key in keys}


def plan_from_reported(provider: ClosedQuestionProviderDeclaration, reported: Any) -> ClosedQuestionPlan:
    """The plan a provider returned, checked against the contract; anything outside it fails loudly."""
    slug = provider.provider_slug
    if not isinstance(reported, Mapping) or set(reported) != {"checks", "items", "findings"}:
        raise CheckProviderFailed(
            f"the closed-question provider {slug} returned {type(reported).__name__}, not {{checks, items, findings}}"
        )
    checks = {}
    if not all(isinstance(reported[key], list | tuple) for key in ("checks", "items")):
        raise CheckProviderFailed(f"the closed-question provider {slug} returned checks or items that are not lists")
    for entry in reported["checks"]:
        check = ModuleClosedQuestion(**_strings(slug, "the check", entry, CHECK_KEYS))
        if check.check_id not in provider.check_ids:
            raise CheckProviderFailed(f"the closed-question provider {slug} planned {check.check_id}, which its manifest does not declare")
        checks[check.check_id] = check
    items = []
    for entry in reported["items"]:
        item = PlannedItem(**_strings(slug, "the item", entry, ITEM_KEYS, frozenset({"item"})))
        if item.check_id not in checks:
            raise CheckProviderFailed(
                f"the closed-question provider {slug} planned an item for {item.check_id}, which it declares no question for"
            )
        items.append(item)
    return ClosedQuestionPlan(slug, checks, tuple(items), tuple(findings_reported(slug, provider.check_ids, reported["findings"])))


def plan_closed_questions(
    module_directory: Path, provider: ClosedQuestionProviderDeclaration, root: Path, document_paths: tuple[str, ...]
) -> ClosedQuestionPlan:
    reported = call_entry_point(
        module_directory,
        provider.python_path,
        provider.plan_entry_point,
        provider.provider_slug,
        root=str(root),
        module_root=str(module_directory),
        document_paths=list(document_paths),
    )
    return plan_from_reported(provider, reported)


def conclude_closed_questions(
    module_directory: Path, provider: ClosedQuestionProviderDeclaration, root: Path, settled: Sequence[SettledAnswer]
) -> list[Finding]:
    decided = [
        {
            "check_id": answer.item.check_id,
            "path": answer.item.path,
            "at": answer.item.at,
            "answer": YES if answer.is_yes else NO,
            "passage": answer.passage,
        }
        for answer in settled
    ]
    reported = call_entry_point(
        module_directory,
        provider.python_path,
        provider.conclude_entry_point,
        provider.provider_slug,
        root=str(root),
        module_root=str(module_directory),
        decided=decided,
    )
    return findings_reported(provider.provider_slug, provider.check_ids, reported)
