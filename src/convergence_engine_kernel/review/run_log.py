"""The run log record: one YAML file per battery run (`guideline:review-battery` § Run Log), written by the tool so its
time-ordered UUID is minted, never typed."""

import datetime
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import yaml

from convergence_engine_kernel.record_kinds import RUN_LOG_DIRECTORY
from convergence_engine_kernel.utc_times import UTCTimeDumper

HEADER = (
    "# A review-battery run (guideline:review-battery § Run Log). Written by `engine-review new-run-log`; add each catch\n"
    "# (a finding that led to a change) before committing, then never edit it.\n"
)

_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{4}-(?P<slug>.+)-(?P<uuid>[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\.yaml$")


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
    follows_run_log_uuid: str | None = None  # the branch's previous run log in this change, so no earlier run is lost
    whole_rerun_reason: str | None = None  # why a run that follows another reviewed the whole change again


def branch_slug(branch: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", branch.lower()).strip("-") or "detached"


def previous_run_log_uuid(names: Sequence[str], branch: str) -> str | None:
    """The UUID of the latest of `names` (run log file names) written on `branch`: names sort by time, then by time-ordered UUID."""
    slug = branch_slug(branch)
    on_branch = [m for name in names if (m := _NAME.match(name)) and m["slug"] == slug]
    return max(on_branch, key=lambda m: m.string)["uuid"] if on_branch else None


def run_log_path(log: RunLog) -> str:
    """`{YYYY-MM-DD}-{HHMM}-{branch-slug}-{run-log-uuid}.yaml`: the UUID tells apart runs on one branch in the same minute."""
    return f"{RUN_LOG_DIRECTORY}/{log.ran_at:%Y-%m-%d}-{log.ran_at:%H%M}-{branch_slug(log.branch)}-{log.run_log_uuid}.yaml"


def _guardrails(log: RunLog) -> dict[str, list[str]]:
    guardrails = {"ran": list(log.ran), "not_applicable": list(log.not_applicable)}
    if log.not_blocking:
        guardrails["not_blocking"] = list(log.not_blocking)
    return guardrails


def render_run_log(log: RunLog) -> str:
    record: dict[str, Any] = {
        "run_log_uuid": log.run_log_uuid,
        "ran_at": log.ran_at,
        "branch": log.branch,
        "mode": log.mode,
        **({"reviewed_head": log.reviewed_head} if log.reviewed_head else {}),
        **({"reviewed_since": log.reviewed_since} if log.reviewed_since else {}),
        **({"follows_run_log_uuid": log.follows_run_log_uuid} if log.follows_run_log_uuid else {}),
        **({"whole_rerun_reason": log.whole_rerun_reason} if log.whole_rerun_reason else {}),
        "lint": {"findings": dict(sorted(log.lint_findings.items()))},
        "guardrails": _guardrails(log),
        "catches": [dict(catch) for catch in log.catches],
    }
    if log.cost is not None:
        record["cost"] = log.cost
    return HEADER + yaml.dump(record, Dumper=UTCTimeDumper, sort_keys=False, allow_unicode=True)


def minute_in_utc(moment: datetime.datetime) -> datetime.datetime:
    return moment.astimezone(datetime.UTC).replace(second=0, microsecond=0)
