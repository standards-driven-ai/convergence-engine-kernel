"""The run log record: one YAML file per battery run (`guideline:review-battery` § Run Log), written by the tool so its
time-ordered UUID is minted, never typed."""

import datetime
import re
from dataclasses import dataclass, field
from typing import Any

import yaml

from convergence_engine_kernel.document_kinds import RUN_LOG_DIRECTORY
from convergence_engine_kernel.utc_times import UTCTimeDumper

HEADER = (
    "# A review-battery run (guideline:review-battery § Run Log). Written by `engine-review new-run-log`; add each catch\n"
    "# (a finding that led to a change) before committing, then never edit it.\n"
)


@dataclass(frozen=True)
class RunLog:
    run_log_uuid: str
    ran_at: datetime.datetime  # UTC, to the minute
    branch: str
    mode: str
    lint_findings: dict[str, int]  # by check ID, before fixes
    ran: tuple[str, ...]
    not_applicable: tuple[str, ...]
    not_blocking: tuple[str, ...] = ()  # among ran: beside a signed Change during a signing trial, its findings recorded, never blocking
    catches: tuple[dict[str, str], ...] = ()
    cost: dict[str, Any] | None = field(default=None)
    reviewed_head: str | None = None  # the commit reviewed; the next re-run passes it as --since-reviewed-head
    reviewed_since: str | None = None  # on a re-run, the commit its diff started from


def branch_slug(branch: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", branch.lower()).strip("-") or "detached"


def run_log_path(log: RunLog) -> str:
    """`{YYYY-MM-DD}-{HHMM}-{branch-slug}-{run-log-uuid}.yaml`: the UUID tells apart runs on one branch in the same minute."""
    return f"{RUN_LOG_DIRECTORY}/{log.ran_at:%Y-%m-%d}-{log.ran_at:%H%M}-{branch_slug(log.branch)}-{log.run_log_uuid}.yaml"


def _guardrails(log: RunLog) -> dict[str, list[str]]:
    guardrails = {"ran": list(log.ran), "not_applicable": list(log.not_applicable)}
    if log.not_blocking:
        guardrails["not_blocking"] = list(log.not_blocking)
    return guardrails


def render_run_log(log: RunLog) -> str:
    document: dict[str, Any] = {
        "run_log_uuid": log.run_log_uuid,
        "ran_at": log.ran_at,
        "branch": log.branch,
        "mode": log.mode,
        **({"reviewed_head": log.reviewed_head} if log.reviewed_head else {}),
        **({"reviewed_since": log.reviewed_since} if log.reviewed_since else {}),
        "lint": {"findings": dict(sorted(log.lint_findings.items()))},
        "guardrails": _guardrails(log),
        "catches": [dict(catch) for catch in log.catches],
    }
    if log.cost is not None:
        document["cost"] = log.cost
    return HEADER + yaml.dump(document, Dumper=UTCTimeDumper, sort_keys=False, allow_unicode=True)


def minute_in_utc(moment: datetime.datetime) -> datetime.datetime:
    return moment.astimezone(datetime.UTC).replace(second=0, microsecond=0)
