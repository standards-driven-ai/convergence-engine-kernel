"""What guardrails cost across runs: from the run logs of the repositories given, per domain, the increase over the first
pass that the guardrails add and that the rework they lead to adds, as a median with its range and run count; and each
measured run's cost set beside the size of its change and, where the reading-scope measurement recorded it, beside the
reference material its reviewers read.

Pure apart from `read_run_logs` and `read_run_costs`. A run counts only when its log carries what the figure needs: phases
for the increases, a measured cost from schema version 2 for cost against size. The others are counted apart, never
mixed in, so older logs that hold only a total are named rather than guessed at.
"""

import statistics
from collections.abc import Callable
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Any

from convergence_engine_kernel.record_kinds import ENGINE_IDENTITY_FILE, RUN_LOG_BACKFILL_DIRECTORY, RUN_LOG_DIRECTORY, RUN_LOG_TOKEN_COUNTS
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

KERNEL_DOMAIN = "kernel"
INCREASES = ("guardrails", "rework")  # each measured against the first pass


@dataclass(frozen=True)
class RunPhases:
    path: str
    domain: str
    phases: dict[str, dict[str, int]] | None  # None: the log carries no phase split


@dataclass(frozen=True)
class Spread:
    median: float
    low: float
    high: float
    runs: int


@dataclass
class DomainTrend:
    domain: str
    fresh: dict[str, Spread] = field(default_factory=dict)  # by increase: guardrails, rework (ratios over the first pass)
    cached: dict[str, Spread] = field(default_factory=dict)
    unsplit_runs: int = 0  # logs without phases, or without a first pass to compare with


def repository_domain(root: Path) -> str:
    """The engine's slug from its identity file; the kernel when there is none."""
    identity_path = root / ENGINE_IDENTITY_FILE
    if identity_path.is_file():
        try:
            identity = load_yaml(identity_path.read_text(encoding="utf-8"))
        except YAMLError:
            identity = None
        if isinstance(identity, dict) and isinstance(identity.get("engine_slug"), str):
            return str(identity["engine_slug"])
    return KERNEL_DOMAIN


def run_phases(path: str, record: Any, default_domain: str) -> RunPhases:
    cost = record.get("cost") if isinstance(record, dict) else None
    if not isinstance(cost, dict):
        return RunPhases(path, default_domain, None)
    domain = str(cost["domain"]) if isinstance(cost.get("domain"), str) else default_domain
    phases = cost.get("phases")
    return RunPhases(path, domain, phases if isinstance(phases, dict) else None)


def read_run_logs(roots: list[Path]) -> list[RunPhases]:
    runs: list[RunPhases] = []
    for root in roots:
        domain = repository_domain(root)
        for path in sorted((root / RUN_LOG_DIRECTORY).glob("*.yaml")):
            try:
                record = load_yaml(path.read_text(encoding="utf-8"))
            except YAMLError:
                continue
            runs.append(run_phases(str(path), record, domain))
    return runs


def _tokens(phases: dict[str, dict[str, int]], phase: str, kind: str) -> int:
    value = phases.get(phase, {}).get(kind, 0) if isinstance(phases.get(phase), dict) else 0
    return value if isinstance(value, int) else 0


def _spread(values: list[float]) -> Spread | None:
    return Spread(statistics.median(values), min(values), max(values), len(values)) if values else None


def trends(runs: list[RunPhases]) -> list[DomainTrend]:
    by_domain: dict[str, DomainTrend] = {}
    ratios: dict[tuple[str, str, str], list[float]] = {}
    for run in runs:
        trend = by_domain.setdefault(run.domain, DomainTrend(run.domain))
        if run.phases is None or _tokens(run.phases, "first_pass", "fresh_tokens") <= 0:
            trend.unsplit_runs += 1
            continue
        for kind, key in (("fresh", "fresh_tokens"), ("cached", "cache_read_tokens")):
            base = _tokens(run.phases, "first_pass", key)
            if base <= 0:
                continue
            for increase in INCREASES:
                ratios.setdefault((run.domain, kind, increase), []).append(_tokens(run.phases, increase, key) / base)
    for (domain, kind, increase), values in ratios.items():
        spread = _spread(values)
        if spread is not None:
            getattr(by_domain[domain], kind)[increase] = spread
    return sorted(by_domain.values(), key=lambda trend: trend.domain)


def _percent(ratio: float) -> str:
    return f"{ratio * 100:.0f}%"


def render_text(domain_trends: list[DomainTrend]) -> str:
    lines = [
        "| Domain | Tokens | Guardrails add (median, range) | Rework adds (median, range) | Runs | Runs without phases |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for trend in domain_trends:
        for kind in ("fresh", "cached"):
            spreads: dict[str, Spread] = getattr(trend, kind)
            cells = [
                f"{_percent(spreads[increase].median)} ({_percent(spreads[increase].low)} to {_percent(spreads[increase].high)})"
                if increase in spreads
                else "none"
                for increase in INCREASES
            ]
            runs = max((spread.runs for spread in spreads.values()), default=0)
            lines.append(f"| {trend.domain} | {kind} | {cells[0]} | {cells[1]} | {runs} | {trend.unsplit_runs} |")
    return "\n".join(lines) + "\n\nEach increase is over the first pass's tokens in the same run.\n"


def headline(domain_trends: list[DomainTrend]) -> list[str]:
    """One sentence per domain on fresh tokens, the figure the maintainer presents."""
    sentences = []
    for trend in domain_trends:
        guardrails, rework = trend.fresh.get("guardrails"), trend.fresh.get("rework")
        if guardrails is None or rework is None:
            sentences.append(f"{trend.domain}: no run with phases yet ({trend.unsplit_runs} without).")
            continue
        sentences.append(
            f"{trend.domain}: guardrails add {_percent(guardrails.median)} fresh tokens to the first pass "
            f"(range {_percent(guardrails.low)} to {_percent(guardrails.high)}), "
            f"and rework adds {_percent(rework.median)} ({_percent(rework.low)} to {_percent(rework.high)}), "
            f"over {guardrails.runs} run(s)."
        )
    return sentences


@dataclass(frozen=True)
class RunCost:
    """One measured run: what it cost, and the size of what it reviewed."""

    name: str  # the run log's file name, or its backfill's under backfills/
    domain: str
    totals: dict[str, int]
    first_request_tokens: tuple[int, ...]  # one per reviewer
    files_changed: int | None  # None where the size is unknown
    lines_changed: int | None  # added and removed
    reference_tokens: int | None  # what the reviewers read of the reference material; None unless every reviewer recorded it


def _whole(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _reference_tokens(reviewers: list[Any]) -> int | None:
    read = [entry.get("reading", {}).get("reference", {}).get("approximate_tokens") for entry in reviewers if isinstance(entry, dict)]
    counts = [_whole(value) for value in read]
    return sum(count for count in counts if count is not None) if reviewers and None not in counts else None


def run_cost(name: str, record: Any, default_domain: str) -> RunCost | None:
    """A measured cost from schema version 2, else None."""
    cost = record.get("cost") if isinstance(record, dict) else None
    if not isinstance(cost, dict) or cost.get("measured") is not True or not isinstance(cost.get("totals"), dict):
        return None
    totals = {key: _whole(cost["totals"].get(key)) or 0 for key in RUN_LOG_TOKEN_COUNTS}
    listed = cost.get("reviewers")
    reviewers: list[Any] = listed if isinstance(listed, list) else []
    first = tuple(count for entry in reviewers if isinstance(entry, dict) and (count := _whole(entry.get("first_request_tokens"))))
    size = record.get("change_size") if isinstance(record.get("change_size"), dict) else {}
    added, removed = _whole(size.get("lines_added")), _whole(size.get("lines_removed"))
    domain = str(cost["domain"]) if isinstance(cost.get("domain"), str) else default_domain
    lines = added + removed if added is not None and removed is not None else None
    return RunCost(name, domain, totals, first, _whole(size.get("files_changed")), lines, _reference_tokens(reviewers))


def read_run_costs(roots: list[Path]) -> list[RunCost]:
    runs: list[RunCost] = []
    for root in roots:
        domain = repository_domain(root)
        logs = sorted((root / RUN_LOG_DIRECTORY).glob("*.yaml"))
        for path in [*logs, *sorted((root / RUN_LOG_BACKFILL_DIRECTORY).glob("*.yaml"))]:
            try:
                record = load_yaml(path.read_text(encoding="utf-8"))
            except YAMLError:
                continue
            run = run_cost(str(path.relative_to(root / RUN_LOG_DIRECTORY)), record, domain)
            if run is not None:
                runs.append(run)
    return runs


def _ranked_correlation(pairs: list[tuple[int, int]]) -> str:
    """How closely the second figure rises with the first, as a rank correlation from -1 to 1, or why none is given."""
    if len(pairs) < 3:
        return f"too few runs ({len(pairs)})"
    try:
        return f"{statistics.correlation([a for a, _ in pairs], [b for _, b in pairs], method='ranked'):.2f} over {len(pairs)} runs"
    except statistics.StatisticsError:
        return f"undefined over {len(pairs)} runs: one figure does not vary"


def _paired(runs: list[RunCost], by: Callable[[RunCost], int | None]) -> list[tuple[int, int]]:
    return [(value, run.totals["cache_read_tokens"]) for run in runs if (value := by(run)) is not None]


def render_cost_against_size(runs: list[RunCost]) -> str:
    """Per engine: each measured run's tokens beside the size of its change and the reference material read, then a summary."""
    lines = [
        "| Engine | Run log | Files | Lines changed | Requests | Uncached input | Cache write 5m | Cache write 1h | Cache read | Output "
        "| Reference read (approx.) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    domains = sorted({run.domain for run in runs})
    for domain in domains:
        for run in sorted(
            (run for run in runs if run.domain == domain), key=lambda run: (run.lines_changed is None, run.lines_changed or 0)
        ):
            counts = " | ".join(f"{run.totals[key]:,}" for key in RUN_LOG_TOKEN_COUNTS)
            size = [("unknown" if value is None else f"{value:,}") for value in (run.files_changed, run.lines_changed)]
            reference = "not recorded" if run.reference_tokens is None else f"{run.reference_tokens:,}"
            lines.append(f"| {domain} | {run.name} | {size[0]} | {size[1]} | {counts} | {reference} |")
    lines.append("")
    for domain in domains:
        own = [run for run in runs if run.domain == domain]
        first = [count for run in own for count in run.first_request_tokens]
        fixed = f"median first request {statistics.median(first):,.0f} tokens" if first else "no first request recorded"
        lines.append(
            f"{domain}: {len(own)} measured run(s); {fixed}; cache reads against lines changed: "
            f"{_ranked_correlation(_paired(own, lambda run: run.lines_changed))}; against reference read: "
            f"{_ranked_correlation(_paired(own, lambda run: run.reference_tokens))}."
        )
    return "\n".join(lines) + "\n"


# The reference palette's first two categorical slots and its chart chrome, light and dark (validated: dataviz skill).
_STYLE = """
.viz-root { --surface: #fcfcfb; --ink: #0b0b0b; --ink-2: #52514e; --muted: #898781; --grid: #e1e0d9;
  --guardrails: #2a78d6; --rework: #eb6834; font-family: system-ui, sans-serif; }
@media (prefers-color-scheme: dark) { .viz-root { --surface: #1a1a19; --ink: #f0efec; --ink-2: #c3c2b7; --grid: #2c2c2a;
  --guardrails: #3987e5; --rework: #d95926; } }
text { fill: var(--ink-2); font-size: 12px; } .title { fill: var(--ink); font-size: 14px; font-weight: 600; }
.axis { fill: var(--muted); font-size: 11px; } .grid { stroke: var(--grid); stroke-width: 1; }
.range { stroke-width: 2; stroke-linecap: round; } .dot { stroke: var(--surface); stroke-width: 2; }
.guardrails { stroke: var(--guardrails); } .guardrails.dot { fill: var(--guardrails); }
.rework { stroke: var(--rework); } .rework.dot { fill: var(--rework); }
"""


def render_svg(domain_trends: list[DomainTrend]) -> str:
    """A small dot-and-range chart of fresh-token increases per domain: one row each for guardrails and rework."""
    shown = [trend for trend in domain_trends if trend.fresh]
    left, right, top, row = 150, 540, 64, 22
    height = top + max(1, len(shown)) * row * 2 + 40
    largest = max((spread.high for trend in shown for spread in trend.fresh.values()), default=1.0) or 1.0
    scale = (right - left) / largest

    def x(ratio: float) -> float:
        return left + ratio * scale

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="viz-root" width="640" height="{height}" viewBox="0 0 640 {height}" role="img">',
        f"<style>{_STYLE}</style>",
        f'<rect width="640" height="{height}" fill="var(--surface)"/>',
        '<text class="title" x="16" y="24">Fresh tokens guardrails and rework add to the first pass</text>',
        f'<circle class="guardrails dot" cx="{left}" cy="44" r="5"/><text x="{left + 10}" y="48">guardrails</text>',
        f'<circle class="rework dot" cx="{left + 90}" cy="44" r="5"/><text x="{left + 100}" y="48">rework</text>',
    ]
    for step in range(5):
        ratio = largest * step / 4
        parts.append(f'<line class="grid" x1="{x(ratio):.1f}" x2="{x(ratio):.1f}" y1="{top - 6}" y2="{height - 30}"/>')
        parts.append(f'<text class="axis" x="{x(ratio):.1f}" y="{height - 14}" text-anchor="middle">{_percent(ratio)}</text>')
    for index, trend in enumerate(shown):
        for offset, increase in enumerate(INCREASES):
            spread = trend.fresh.get(increase)
            y = top + (index * 2 + offset) * row + row / 2
            if offset == 0:
                parts.append(f'<text x="16" y="{y + row / 2 + 4:.1f}">{escape(trend.domain)}</text>')
            if spread is None:
                continue
            tip = escape(
                f"{trend.domain}, {increase}: median {_percent(spread.median)}, "
                f"range {_percent(spread.low)} to {_percent(spread.high)}, {spread.runs} run(s)"
            )
            parts.append(
                f'<g><title>{tip}</title><line class="range {increase}" x1="{x(spread.low):.1f}" x2="{x(spread.high):.1f}" '
                f'y1="{y:.1f}" y2="{y:.1f}"/><circle class="{increase} dot" cx="{x(spread.median):.1f}" cy="{y:.1f}" r="5"/>'
                f'<rect x="{x(spread.low) - 6:.1f}" y="{y - 9:.1f}" width="{x(spread.high) - x(spread.low) + 12:.1f}" height="18" '
                'fill="transparent"/></g>'
            )
            parts.append(
                f'<text class="axis" x="{x(spread.high) + 10:.1f}" y="{y + 4:.1f}">{_percent(spread.median)}, n={spread.runs}</text>'
            )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
