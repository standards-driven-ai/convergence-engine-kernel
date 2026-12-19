"""A hybrid run as JSON, for comparison and the run log, and as Markdown, for the guard report.

Cost is the service's reported input tokens times the list price in `review.closed_questions`: an estimate; the
provider's console is the record.
"""

import json
from collections import Counter
from dataclasses import asdict
from decimal import ROUND_HALF_EVEN, Decimal

from convergence_engine_kernel.review.hybrid.findings import VERDICT_ORDER, Finding
from convergence_engine_kernel.review.hybrid.run import HybridRun

GROUP_AT = 4  # identical rule-based findings on this many files or more are listed once


def dollars(amount: Decimal) -> str:
    return f"${amount.quantize(Decimal('0.0001'), rounding=ROUND_HALF_EVEN)}"


def run_json(run: HybridRun, price_per_million: Decimal, extra: dict[str, object]) -> str:
    return json.dumps(
        {
            **extra,
            "model": run.model,
            "guardrails": run.guardrails,
            "requests": len(run.requests),
            "questions": run.questions,
            "input_tokens": run.input_tokens,
            "output_tokens": run.output_tokens,
            "cost_usd": str(run.cost(price_per_million)),
            "seconds": round(run.seconds, 2),
            "long_context_requests": sum(1 for request in run.requests if request.long_context),
            "withheld_subjects": run.withheld,
            "failed_requests": run.failed,
            "findings": [asdict(finding) for finding in run.findings],
            "review": [asdict(item) for item in run.review],
            "unsettled_advisories": [asdict(item) for item in run.unsettled],
        },
        indent=2,
    )


def finding_lines(findings: list[Finding]) -> list[str]:
    groups: dict[tuple[str, str, str], list[Finding]] = {}
    for finding in findings:
        if finding.confidence is None:
            groups.setdefault((finding.check, finding.verdict, finding.correction), []).append(finding)
    grouped = {id(member) for members in groups.values() if len(members) >= GROUP_AT for member in members}
    lines: list[str] = []
    for (check, verdict, correction), members in groups.items():
        if len(members) >= GROUP_AT:
            places = ", ".join(f"`{member.location.render()}`" for member in members)
            lines.append(f"{len(lines) + 1}. **{verdict}** ({check}, {len(members)} places): {correction} — {places}")
    for finding in findings:
        if id(finding) in grouped:
            continue
        confidence = "" if finding.confidence is None else f", {finding.confidence:.2f}"
        lines.append(
            f"{len(lines) + 1}. `{finding.location.render()}` **{finding.verdict}** ({finding.check}{confidence}): "
            f"{finding.correction} — «{finding.item[:160]}»"
        )
    return lines


def run_markdown(run: HybridRun, price_per_million: Decimal, title: str) -> str:
    lines = [
        f"# Hybrid run: {title}",
        "",
        f"**Model:** `{run.model}` · **Time:** {run.seconds:.1f} s · **Requests:** {len(run.requests)} ({run.questions} questions) · "
        f"**Input tokens:** {run.input_tokens:,} · **Cost:** {dollars(run.cost(price_per_million))}",
        f"**Withheld:** {run.withheld} · **Failed requests:** {run.failed} · **For agent review:** {len(run.review)} · "
        f"**Unsettled advisories (not sent to agents):** {len(run.unsettled)}",
        "",
        "| Guardrail | " + " | ".join(VERDICT_ORDER) + " | for agent review |",
        "| --- | " + " | ".join("---" for _ in VERDICT_ORDER) + " | --- |",
    ]
    counts = Counter((finding.guardrail, finding.verdict) for finding in run.findings)
    review = Counter(item.guardrail for item in run.review)
    lines += [
        f"| {slug} | " + " | ".join(str(counts[(slug, verdict)]) for verdict in VERDICT_ORDER) + f" | {review[slug]} |"
        for slug in run.guardrails
    ]
    for slug in run.guardrails:
        mine = [finding for finding in run.findings if finding.guardrail == slug]
        items = [item for item in run.review if item.guardrail == slug]
        if not mine and not items:
            continue
        lines += ["", f"## {slug}", "", *finding_lines(mine)]
        if items:
            lines += ["", "For the agent:", ""] + [
                f"- `{item.location.render()}` ({item.check}, {item.reason}): «{item.item[:160]}»" for item in items
            ]
    return "\n".join(lines) + "\n"
