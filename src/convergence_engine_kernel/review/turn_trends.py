"""Turns across runs, from the runs whose logs or backfills recorded each reviewer's `turns_by_class`: each guardrail set
against the others and all of them together, per engine and with the models that ran, beside its cost, its findings by
verdict class (where the log or backfill recorded them) and the findings that led to a fix (the run log's `catches`);
and per run, turns per reviewer by class (`registry:turn-classes`), with
the kernel commit that classed them, so counts classed by different rules are never mixed unawares.

Pure apart from `read_run_turns`.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.record_kinds import RUN_LOG_BACKFILL_DIRECTORY, RUN_LOG_DIRECTORY, VERDICT_CLASSES
from convergence_engine_kernel.review.cost_trends import repository_domain
from convergence_engine_kernel.review.turn_classes import class_parents, top_class
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

_UUID_AND_SUFFIX = len("-01a25ae7-906b-74e6-b063-fe423e6abbb2.yaml")


@dataclass(frozen=True)
class ReviewerCounts:
    guardrail: str
    model: str
    turns_by_class: dict[str, int]
    cache_read_tokens: int


@dataclass(frozen=True)
class RunTurns:
    run: str  # the run log's file name, its UUID left out
    domain: str
    classed_at_kernel_commit: str | None
    reviewers: tuple[ReviewerCounts, ...]
    fixes_by_guardrail: dict[str, int]  # the run log's catches, by the guardrail that caught each
    findings_by_guardrail: dict[str, dict[str, int]] | None = None  # by verdict class; None when not recorded


def _recorded_findings(log: Any, backfill: Any) -> dict[str, dict[str, int]] | None:
    """The findings by guardrail and verdict class a version-2 log records, else its backfill; None when neither does."""
    guardrails = log.get("guardrails") if isinstance(log, dict) else None
    logged = guardrails.get("findings") if isinstance(guardrails, dict) else None
    backfilled = backfill.get("findings") if isinstance(backfill, dict) else None
    for findings in (logged, backfilled):
        if isinstance(findings, dict):
            return {str(slug): dict(counts) for slug, counts in findings.items() if isinstance(counts, dict)}
    return None


def _reviewer(entry: Any) -> ReviewerCounts | None:
    if not isinstance(entry, dict) or not isinstance(entry.get("turns_by_class"), dict):
        return None
    turns = {name: counts["turns"] for name, counts in entry["turns_by_class"].items() if isinstance(counts, dict)}
    return ReviewerCounts(str(entry.get("guardrail")), str(entry.get("model")), turns, int(entry.get("cache_read_tokens") or 0))


def run_turns(name: str, log: Any, backfill: Any, default_domain: str) -> RunTurns | None:
    """A run's turns from its log, or from its backfill where the log has none; None when neither recorded them."""
    for record, commit_field in ((log, "kernel_commit"), (backfill, "backfilled_at_kernel_commit")):
        cost = record.get("cost") if isinstance(record, dict) else None
        if not isinstance(record, dict) or not isinstance(cost, dict) or not isinstance(cost.get("reviewers"), list):
            continue
        reviewers = tuple(counts for entry in cost["reviewers"] if (counts := _reviewer(entry)))
        if reviewers:
            catches = log.get("catches") if isinstance(log, dict) else None
            listed = catches if isinstance(catches, list) else []
            fixes = Counter(str(catch.get("by")) for catch in listed if isinstance(catch, dict))
            commit = record.get(commit_field)
            domain = str(cost["domain"]) if isinstance(cost.get("domain"), str) else default_domain
            return RunTurns(
                name[:-_UUID_AND_SUFFIX],
                domain,
                commit if isinstance(commit, str) else None,
                reviewers,
                dict(fixes),
                _recorded_findings(log, backfill),
            )
    return None


def read_run_turns(roots: list[Path]) -> list[RunTurns]:
    runs: list[RunTurns] = []
    for root in roots:
        domain = repository_domain(root)
        for path in sorted((root / RUN_LOG_DIRECTORY).glob("*.yaml")):
            backfill_path = root / RUN_LOG_BACKFILL_DIRECTORY / path.name
            try:
                log = load_yaml(path.read_text(encoding="utf-8"))
                backfill = load_yaml(backfill_path.read_text(encoding="utf-8")) if backfill_path.is_file() else None
            except YAMLError:
                continue
            run = run_turns(path.name, log, backfill, domain)
            if run is not None:
                runs.append(run)
    return runs


def _per(part: float, whole: int) -> str:
    return f"{part / whole:.1f}" if whole else "-"


def _guardrail_row(engine: str, label: str, runs: Sequence[RunTurns], guardrails: set[str]) -> str:
    reviewers = [reviewer for run in runs for reviewer in run.reviewers if reviewer.guardrail in guardrails]
    turns = sum(sum(reviewer.turns_by_class.values()) for reviewer in reviewers)
    fixes = sum(count for run in runs for guardrail, count in run.fixes_by_guardrail.items() if guardrail in guardrails)
    ran = sum(1 for run in runs if any(reviewer.guardrail in guardrails for reviewer in run.reviewers))
    models = ", ".join(f"{model} ({count})" for model, count in sorted(Counter(reviewer.model for reviewer in reviewers).items()))
    cache_reads = sum(reviewer.cache_read_tokens for reviewer in reviewers)
    return (
        f"| {engine} | {label} | {models} | {ran} | {len(reviewers)} | {turns:,} | {_per(turns, len(reviewers))} | "
        f"{round(cache_reads / len(reviewers)) if reviewers else 0:,} | {_findings_cells(runs, guardrails)} | {fixes} | "
        f"{_per(turns, fixes)} |"
    )


def _findings_cells(runs: Sequence[RunTurns], guardrails: set[str]) -> str:
    """Findings by verdict class and turns per finding, over only the runs that recorded findings."""
    counted = [run for run in runs if run.findings_by_guardrail is not None]
    by_verdict = Counter[str]()
    for run in counted:
        for guardrail, counts in (run.findings_by_guardrail or {}).items():
            if guardrail in guardrails:
                by_verdict.update({verdict: counts.get(verdict, 0) for verdict in VERDICT_CLASSES})
    turns = sum(sum(r.turns_by_class.values()) for run in counted for r in run.reviewers if r.guardrail in guardrails)
    if not counted:
        return "- | -"
    split = "/".join(str(by_verdict[verdict]) for verdict in VERDICT_CLASSES)
    return f"{by_verdict.total()} ({split}) | {_per(turns, by_verdict.total())}"


def render_turns_by_guardrail(runs: Sequence[RunTurns]) -> str:
    """Per engine, each guardrail against the others (most turns first) and all together, then turns per reviewer by class
    per run. Findings, and turns per finding, count only the runs that recorded findings; a fix is a finding that led to a
    change, as the run log's `catches` record it."""
    if not runs:
        return "No run recorded turns by class.\n"
    split = "/".join(VERDICT_CLASSES)
    lines = [
        "| Engine | Guardrail | Models | Runs | Reviewers | Turns | Turns per reviewer | Cache reads per reviewer | "
        f"Findings ({split}) | Turns per finding | Fixes | Turns per fix |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for engine in sorted({run.domain for run in runs}):
        own = [run for run in runs if run.domain == engine]
        turns_by_guardrail = Counter[str]()
        for reviewer in (reviewer for run in own for reviewer in run.reviewers):
            turns_by_guardrail[reviewer.guardrail] += sum(reviewer.turns_by_class.values())
        lines += [_guardrail_row(engine, guardrail, own, {guardrail}) for guardrail, _turns in turns_by_guardrail.most_common()]
        lines.append(_guardrail_row(engine, "**all guardrails**", own, set(turns_by_guardrail)))
    present = [name for name in class_parents() if top_class(name) == name]
    lines += [
        "",
        "Turns per reviewer by class (a parent class includes its subclasses), per run:",
        "",
        "| Run | Engine | Classed at | Reviewers | Turns per reviewer | " + " | ".join(present) + " |",
        "| --- | --- | --- | --- | --- | " + " | ".join("---" for _ in present) + " |",
    ]
    for run in runs:
        by_class = Counter[str]()
        for reviewer in run.reviewers:
            for name, count in reviewer.turns_by_class.items():
                by_class[top_class(name)] += count
        count = len(run.reviewers)
        cells = [_per(by_class[name], count) if by_class[name] else "" for name in present]
        commit = run.classed_at_kernel_commit or "unknown"
        lines.append(f"| {run.run} | {run.domain} | {commit} | {count} | {_per(by_class.total(), count)} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"
