"""The run log record: one YAML file per battery run (`guideline:review-battery` § Run Log), written by the tool so its
time-ordered UUID is minted, never typed. A log is written at the kind's current schema version: what changed, which
guardrails ran and why, and what the run cost and how long it took."""

import datetime
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.record_kinds import (
    RUN_LOG_DIRECTORY,
    RUN_LOG_FIRST_PASS,
    RUN_LOG_RERUN_PASS,
    RUN_LOG_SCHEMA_VERSION,
    VERDICT_CLASSES,
)
from convergence_engine_kernel.utc_times import UTCTimeDumper
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

HEADER = (
    "# A review-battery run (guideline:review-battery § Run Log). Written by `engine-review new-run-log`; add each catch\n"
    "# (a finding that led to a change) before committing, then never edit it.\n"
)


@dataclass(frozen=True)
class ChangeSize:
    """The reviewed diff's size: generated and version-bump-only files left out."""

    files_changed: int
    lines_added: int
    lines_removed: int


@dataclass(frozen=True)
class ReviewedRange:
    since: str  # the commit the reviewed diff started from: the merge base on a first pass, the last reviewed head on a re-run
    head: str  # the commit reviewed; the next re-run passes it as --since-reviewed-head
    rerun_of_run_log_uuid: str | None = None  # on a re-run after fixes, the run whose findings were fixed

    @property
    def run_pass(self) -> str:
        """Its value in `registry:run-passes`."""
        return RUN_LOG_FIRST_PASS if self.rerun_of_run_log_uuid is None else RUN_LOG_RERUN_PASS


@dataclass(frozen=True)
class RunLog:
    run_log_uuid: str
    ran_at: datetime.datetime  # UTC, to the minute
    branch: str
    mode: str
    lint_findings: dict[str, int]  # by check ID, before fixes
    ran: tuple[str, ...]
    not_applicable: tuple[str, ...]
    reviewed: ReviewedRange
    change_size: ChangeSize
    kernel_commit: str  # the kernel the tools ran from: the version of its guardrails, reviewer templates and turn classes
    selection_reasons: dict[str, str]  # each guardrail that ran or was not applicable, and why
    cost: dict[str, Any]  # measured, or `{measured: false}`
    time: dict[str, int] | None = None  # when measured
    guardrail_findings: dict[str, dict[str, int]] = field(default_factory=dict)  # each guardrail that ran: its findings by verdict
    not_blocking: tuple[str, ...] = ()  # among ran: beside a signed Change during a signing trial, its findings recorded, never blocking
    catches: tuple[dict[str, str], ...] = field(default=())


def branch_slug(branch: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", branch.lower()).strip("-") or "detached"


def run_log_path(log: RunLog) -> str:
    """`{YYYY-MM-DD}-{HHMM}-{branch-slug}-{run-log-uuid}.yaml`: the UUID tells apart runs on one branch in the same minute."""
    return f"{RUN_LOG_DIRECTORY}/{log.ran_at:%Y-%m-%d}-{log.ran_at:%H%M}-{branch_slug(log.branch)}-{log.run_log_uuid}.yaml"


def _guardrails(log: RunLog) -> dict[str, Any]:
    guardrails: dict[str, Any] = {"ran": list(log.ran), "not_applicable": list(log.not_applicable)}
    if log.not_blocking:
        guardrails["not_blocking"] = list(log.not_blocking)
    guardrails["reasons"] = {slug: log.selection_reasons[slug] for slug in (*log.ran, *log.not_applicable)}
    guardrails["findings"] = {
        slug: {verdict: log.guardrail_findings[slug].get(verdict, 0) for verdict in VERDICT_CLASSES} for slug in log.ran
    }
    return guardrails


def render_run_log(log: RunLog) -> str:
    reviewed = log.reviewed
    record: dict[str, Any] = {
        "run_log_uuid": log.run_log_uuid,
        "record_schema_version": RUN_LOG_SCHEMA_VERSION,
        "ran_at": log.ran_at,
        "branch": log.branch,
        "mode": log.mode,
        "reviewed_since": reviewed.since,
        "reviewed_head": reviewed.head,
        "run_pass": reviewed.run_pass,
        **({"rerun_of_run_log_uuid": reviewed.rerun_of_run_log_uuid} if reviewed.rerun_of_run_log_uuid else {}),
        "kernel_commit": log.kernel_commit,
        "change_size": {
            "files_changed": log.change_size.files_changed,
            "lines_added": log.change_size.lines_added,
            "lines_removed": log.change_size.lines_removed,
        },
        "lint": {"findings": dict(sorted(log.lint_findings.items()))},
        "guardrails": _guardrails(log),
        "catches": [dict(catch) for catch in log.catches],
        "cost": log.cost,
    }
    if log.time is not None:
        record["time"] = log.time
    return HEADER + yaml.dump(record, Dumper=UTCTimeDumper, sort_keys=False, allow_unicode=True)


def minute_in_utc(moment: datetime.datetime) -> datetime.datetime:
    return moment.astimezone(datetime.UTC).replace(second=0, microsecond=0)


def run_log_uuid_reviewing(directory: Path, reviewed_head: str) -> str | None:
    """The UUID of the latest run log in the directory whose `reviewed_head` is the given commit, or None."""
    for path in sorted(directory.glob("*.yaml"), reverse=True):  # names sort by time, then by time-ordered UUID
        try:
            record = load_yaml(path.read_text(encoding="utf-8"))
        except YAMLError:
            continue
        if isinstance(record, dict) and record.get("reviewed_head") == reviewed_head and isinstance(record.get("run_log_uuid"), str):
            return str(record["run_log_uuid"])
    return None
