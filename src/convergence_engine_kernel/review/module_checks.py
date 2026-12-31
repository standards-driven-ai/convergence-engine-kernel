"""Use case: run a standard module's closed-question guardrails on documents, outside the battery or inside it.

The service answers where `.engine-review.yaml` configures it, a client can be made, and the disclosure gates permit
the repository's content. What it does not answer is owed to a review agent in the session: reported, written out
with its review-agent form, and, given a session, recorded as a run of `answer-owed-closed-questions`, so the stop
guard and the battery see it as work owed. It is never a pass.
"""

import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.errors import InvalidArgument, KernelError, MalformedDocument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.modules.closed_question_providers import (
    ClosedQuestionPlan,
    conclude_closed_questions,
    plan_closed_questions,
)
from convergence_engine_kernel.modules.held import SKIPPED_DIRECTORIES, held_closed_question_providers
from convergence_engine_kernel.modules.loading import load_selected_modules, module_standings
from convergence_engine_kernel.modules.manifest import MANIFEST_FILE, ClosedQuestionProviderDeclaration
from convergence_engine_kernel.procedures.operations import record_items, start_run
from convergence_engine_kernel.review.battery import base_commit, disclosure_gate, read_review_config
from convergence_engine_kernel.review.config import ReviewConfig
from convergence_engine_kernel.review.git import main_checkout
from convergence_engine_kernel.review.hybrid.closed_questions import ClosedQuestionClient, RetryPolicy
from convergence_engine_kernel.review.hybrid.disclosure import sending_refusal
from convergence_engine_kernel.review.hybrid.module_questions import (
    ModuleQuestionRun,
    OwedItem,
    ServiceRoute,
    answer_module_questions,
    review_agent_instructions,
)
from convergence_engine_kernel.review.hybrid.realizations import closed_question_client
from convergence_engine_kernel.review.selection import ChangeSet

OWED_PROCEDURE = "answer-owed-closed-questions"
OWED_STEP = "answer-each"
ClientFactory = Callable[[Path, str], ClosedQuestionClient]


@dataclass(frozen=True)
class ModuleCheckReport:
    provider_slug: str
    findings: list[Finding]
    run: ModuleQuestionRun
    plan: ClosedQuestionPlan
    owed_run_path: str | None  # the run of answer-owed-closed-questions recording what is owed, when a session was given


@dataclass(frozen=True)
class ProviderSite:
    directory: Path  # the standard module's files
    kind_names: frozenset[str]  # the kinds the standard module declares, whose documents its checks are asked of
    provider: ClosedQuestionProviderDeclaration


def closed_question_sites(root: Path) -> list[ProviderSite]:
    """Every closed-question provider of a standard module the repository selects or holds."""
    sites = [
        ProviderSite(module.directory, module.kind_names, provider)
        for module, provider in load_selected_modules(root).closed_question_providers().values()
    ]
    sites += [
        ProviderSite(held.module_directory, held.kind_names, held.provider)
        for held in held_closed_question_providers(root, held_manifest_paths(root), module_standings())
    ]
    return sites


def closed_question_provider(root: Path, provider_slug: str) -> ProviderSite:
    sites = [site for site in closed_question_sites(root) if site.provider.provider_slug == provider_slug]
    if not sites:
        raise InvalidArgument(f"no selected or held standard module provides the closed-question guardrails {provider_slug}")
    if len(sites) > 1:
        raise MalformedDocument(f"the closed-question provider {provider_slug} is offered by more than one standard module")
    return sites[0]


def held_manifest_paths(root: Path) -> list[str]:
    found = []
    for directory, subdirectories, file_names in os.walk(root):
        subdirectories[:] = [name for name in subdirectories if not name.startswith(".") and name not in SKIPPED_DIRECTORIES]
        if MANIFEST_FILE in file_names and Path(directory) != root:
            found.append((Path(directory) / MANIFEST_FILE).relative_to(root).as_posix())
    return found


def _review_config(root: Path) -> ReviewConfig | str:
    try:
        return read_review_config(root)
    except KernelError as error:
        return f"the review configuration cannot be read: {error}"


def service_route(root: Path, config: ReviewConfig | str, client_factory: ClientFactory, retry: RetryPolicy) -> ServiceRoute | str:
    """The closed-question service, or why it is not used: not configured, not permitted, or no client."""
    if isinstance(config, str):
        return config
    if config.closed_questions is None:
        return "no closed-question service is configured (`closed_questions` in .engine-review.yaml)"
    try:
        gate = disclosure_gate(root, base_commit(root, config.base), config)
        refusal = sending_refusal(gate)
        if refusal is not None:
            return f"this repository's content may not go to the closed-question service: {refusal}"
        client = client_factory(main_checkout(root), config.closed_questions.model)
    except KernelError as error:
        return f"the closed-question service cannot be used: {error}"
    return ServiceRoute(client, config.closed_questions, gate.personal_details, retry)


def owed_item_slugs(owed: list[OwedItem]) -> list[str]:
    """One slug per owed item, from its document, check and part; a repeat takes a number."""
    slugs: list[str] = []
    for entry in owed:
        words = f"{PurePosixPath(entry.item.path).stem} {entry.item.check_id} {entry.item.at}"
        slug = re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")
        candidate, number = slug, 2
        while candidate in slugs:
            candidate, number = f"{slug}-{number}", number + 1
        slugs.append(candidate)
    return slugs


def check_module_closed_questions(
    root: Path,
    provider_slug: str,
    document_paths: tuple[str, ...],
    session_id: str | None = None,
    client_factory: ClientFactory | None = None,  # default: the configured model's realization
    retry: RetryPolicy | None = None,
) -> ModuleCheckReport:
    return _check_at_site(root, closed_question_provider(root, provider_slug), document_paths, session_id, client_factory, retry)


def _check_at_site(
    root: Path,
    site: ProviderSite,
    document_paths: tuple[str, ...],
    session_id: str | None,
    client_factory: ClientFactory | None,
    retry: RetryPolicy | None,
) -> ModuleCheckReport:
    directory, provider, provider_slug = site.directory, site.provider, site.provider.provider_slug
    plan = plan_closed_questions(directory, provider, root, document_paths)
    config = _review_config(root)
    service = service_route(root, config, client_factory or closed_question_client, retry or RetryPolicy())
    run = answer_module_questions(plan, service)
    findings = [*plan.findings, *conclude_closed_questions(directory, provider, root, run.settled)]
    owed_run_path = None
    if session_id is not None and run.owed:
        started = start_run(root, OWED_PROCEDURE, session_id)
        owed_run_path = started.relative_to(root).as_posix()
        record_items(root, owed_run_path, OWED_STEP, owed_item_slugs(run.owed))
    return ModuleCheckReport(provider_slug, findings, run, plan, owed_run_path)


def owed_brief(report: ModuleCheckReport) -> str:
    """The owed items with their checks' review-agent forms, for a review agent in the session to answer."""
    lines = [f"# Closed questions owed to a review agent: {report.provider_slug}", ""]
    if report.owed_run_path:
        lines += [f"Recorded as owed in `{report.owed_run_path}`; record each item's `answer` step once it is answered.", ""]
    slugs = owed_item_slugs(report.run.owed)
    for check_id in dict.fromkeys(entry.item.check_id for entry in report.run.owed):
        lines += [f"## {check_id}", "", review_agent_instructions(report.plan.checks[check_id]), ""]
        for slug, entry in zip(slugs, report.run.owed, strict=True):
            if entry.item.check_id == check_id:
                lines += [
                    f"### `{slug}`: {entry.item.path}, {entry.item.at}",
                    "",
                    f"Owed because {entry.reason}.",
                    "",
                    entry.item.state,
                    "",
                ]
    return "\n".join(lines)


def document_kind(text: str | None, kind_names: frozenset[str]) -> str | None:
    """Which of `kind_names` a file is a document of, by the `{kind}_uuid` in its front matter; None when none."""
    if text is None:
        return None
    split = split_front_matter(text)
    fields = parse_front_matter(split.front_matter_text).fields if split.front_matter_text is not None else None
    return next((kind for kind in sorted(kind_names) if fields and f"{kind}_uuid" in fields), None)


def check_changed_documents(
    root: Path,
    change_set: ChangeSet,
    session_id: str | None = None,
    client_factory: ClientFactory | None = None,  # default: the configured model's realization
    retry: RetryPolicy | None = None,
) -> list[ModuleCheckReport]:
    """Every selected or held standard module's closed-question guardrails over the change's documents of that standard module's kinds."""
    reports = []
    for site in closed_question_sites(root):
        paths = tuple(changed.path for changed in change_set.files if document_kind(changed.after_text, site.kind_names))
        if paths:
            reports.append(_check_at_site(root, site, paths, session_id, client_factory, retry))
    return reports


def module_check_lines(reports: list[ModuleCheckReport], briefs: dict[str, Path]) -> list[str]:
    """The review context's section on the standard module closed-question guardrails the change's documents were asked."""
    lines = ["## Standard module closed-question guardrails", ""]
    if not reports:
        return [*lines, "No changed document is of a kind whose standard module declares closed-question guardrails.", ""]
    for report in reports:
        run = report.run
        lines += [
            f"**{report.provider_slug}:** {len(report.plan.items)} questions; {run.by_service} answered by the service, "
            f"{len(run.owed)} owed to the session's review agents. Each finding gates as a violation.",
            "",
        ]
        lines += [f"- `{finding.path}` {finding.check_id} {finding.message}" for finding in report.findings]
        lines += [
            f"- `{entry.item.path}` {entry.item.check_id} {entry.item.at}: owed to a review agent ({entry.reason})" for entry in run.owed
        ]
        if report.provider_slug in briefs:
            lines.append(f"- Owed items, with each check's review-agent form: `{briefs[report.provider_slug]}`")
        if report.owed_run_path:
            lines.append(f"- Recorded as owed in `{report.owed_run_path}`")
        lines.append("")
    return lines
