"""Score the current hybrid guardrails on a fixed past change against a reference list of what a review found there.

One reference per past change; each evaluation appends one line of metrics to `EXPERIMENTS_LOG`, so changes to the
guardrails are judged one at a time.
"""

import json
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path

from convergence_engine_kernel.review.hybrid.compare import Place, place_from_row, same_place
from convergence_engine_kernel.review.hybrid.run import HybridRun

EXPERIMENTS_LOG = "guard-log/hybrid-comparisons/experiments.jsonl"


@dataclass(frozen=True)
class Reference:
    name: str
    base: str
    head: str
    description: str | None  # path, relative to the repository root, of the description the review read
    places: tuple[Place, ...]


@dataclass(frozen=True)
class Score:
    total: int  # reference places in scope
    found: int  # a hybrid finding at the place
    queued: int  # no finding, but an item for the guardrail's agent at the place
    missed: int
    hybrid_only: int  # violations and escalations with no reference counterpart
    review_items: int
    unsettled: int
    requests: int
    questions: int
    input_tokens: int
    estimated_cost_usd: str
    seconds: float

    @property
    def caught(self) -> int:
        return self.found + self.queued


def reference_from_json(text: str) -> Reference:
    data = json.loads(text)
    return Reference(
        data["name"], data["base"], data["head"], data.get("description"), tuple(place_from_row(row) for row in data["places"])
    )


def run_places(run: HybridRun) -> tuple[list[Place], list[Place]]:
    """(finding places, review-item places) of a hybrid run."""
    findings = [Place(f.guardrail, f.location.path, f.location.line, f.location.section, f.verdict, f.correction) for f in run.findings]
    review = [Place(r.guardrail, r.location.path, r.location.line, r.location.section, "review", r.reason) for r in run.review]
    return findings, review


def score(reference: Reference, run: HybridRun, price_per_million: Decimal) -> tuple[Score, list[Place], list[Place]]:
    """The score, the reference places missed, and the hybrid-only violations and escalations."""
    findings, review = run_places(run)
    found = queued = 0
    missed: list[Place] = []
    matched: set[int] = set()
    for place in reference.places:
        hits = [index for index, finding in enumerate(findings) if same_place(place, finding)]
        if hits:
            found += 1
            matched.update(hits)
        elif any(same_place(place, item) for item in review):
            queued += 1
        else:
            missed.append(place)
    hybrid_only = [f for index, f in enumerate(findings) if index not in matched and f.verdict in ("violation", "escalation")]
    result = Score(
        total=len(reference.places),
        found=found,
        queued=queued,
        missed=len(missed),
        hybrid_only=len(hybrid_only),
        review_items=len(run.review),
        unsettled=len(run.unsettled),
        requests=len(run.requests),
        questions=run.questions,
        input_tokens=run.input_tokens,
        estimated_cost_usd=str(run.cost(price_per_million).quantize(Decimal("0.0001"))),
        seconds=round(run.seconds, 2),
    )
    return result, missed, hybrid_only


def log_line(label: str, reference: Reference, result: Score, model: str) -> str:
    return json.dumps({"label": label, "reference": reference.name, "model": model, **asdict(result)})


def append_experiment(root: Path, line: str) -> Path:
    path = root / EXPERIMENTS_LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as log:
        log.write(line + "\n")
    return path


def summary(label: str, reference: Reference, result: Score) -> str:
    return (
        f"{label} on {reference.name}: caught {result.caught}/{result.total} (found {result.found}, queued {result.queued}), "
        f"missed {result.missed}, hybrid-only {result.hybrid_only}, for agents {result.review_items}, unsettled {result.unsettled}, "
        f"{result.requests} requests / {result.questions} questions, {result.input_tokens:,} tokens, "
        f"~${result.estimated_cost_usd}, {result.seconds} s"
    )
