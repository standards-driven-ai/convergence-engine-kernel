"""Backfilling a run logged before schema version 2: its reviewers' cost and time, recovered from the harness's transcripts
where they survive, written beside its log as a `run_log_backfill` record (`guideline:review-battery` § Run Log). The
log itself is never edited, and what it reviewed is not recovered.

Reviewers launched before the `guard:{guardrail}` tag existed are known by their description naming one of the
guardrails the log says ran: a blind reader by `reader` or `blind`, any other by the guardrail's slug (alone or after
`guard-`), or by its first word beside `guard`. Pure apart from `read_run_log`, `window_start` and `write_backfill`.
"""

import datetime
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import create_atomically
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.identity import mint_time_ordered_uuid
from convergence_engine_kernel.record_kinds import (
    RUN_LOG_BACKFILL_DIRECTORY,
    RUN_LOG_BACKFILL_SCHEMA_VERSION,
    RUN_LOG_DIRECTORY,
    VERDICT_CLASSES,
)
from convergence_engine_kernel.review.costs import guardrail_of
from convergence_engine_kernel.utc_times import UTCTimeDumper, as_aware_time
from convergence_engine_kernel.yaml_loading import load_yaml

BLIND_READING_GUARDRAIL = "explain-back"
HEADER = (
    "# The cost and time of a run logged before run logs recorded them (guideline:review-battery § Run Log), recovered from\n"
    "# the harness's transcripts and written by `engine-review backfill-run-log`. Turns by class, where given, follow\n"
    "# registry:turn-classes at backfilled_at_kernel_commit. Findings, where given, are counted from each\n"
    "# reviewer's report. What the run reviewed is not recovered.\n"
)
_WORD = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class LoggedRun:
    name: str  # the run log's file name
    run_log_uuid: str
    ran_at: datetime.datetime
    branch: str
    ran: tuple[str, ...]
    schema_version: int


def read_run_log(path: Path) -> LoggedRun:
    record = load_yaml(path.read_text(encoding="utf-8"))
    ran_at = as_aware_time(record.get("ran_at")) if isinstance(record, dict) else None
    guardrails = record.get("guardrails") if isinstance(record, dict) else None
    if not isinstance(record, dict) or ran_at is None or not isinstance(guardrails, dict) or not isinstance(guardrails.get("ran"), list):
        raise InvalidArgument(f"{path.name} is not a run log")
    version = record.get("record_schema_version", 1)
    return LoggedRun(path.name, str(record["run_log_uuid"]), ran_at, str(record["branch"]), tuple(guardrails["ran"]), int(version))


def legacy_guardrail(ran: tuple[str, ...]) -> Callable[[dict[str, Any]], str | None]:
    """Which of the guardrails that ran an untagged reviewer's description names, if any."""

    def guardrail(meta: dict[str, Any]) -> str | None:
        tagged = guardrail_of({"description": meta.get("description", "")})
        if tagged in ran:
            return tagged
        description = re.sub(r"(?<![a-z0-9])guard-", "guard ", str(meta.get("description", "")).lower())
        words = set(_WORD.findall(description))
        if BLIND_READING_GUARDRAIL in ran and ("reader" in words or "blind" in words):
            return BLIND_READING_GUARDRAIL
        named = [slug for slug in ran if re.search(rf"(?<![a-z0-9-]){re.escape(slug)}(?![a-z0-9-])", description)]
        if named:
            return max(named, key=len)
        if "guard" in description:
            by_first_word = [slug for slug in ran if slug.split("-")[0] in words]
            if len(by_first_word) == 1:
                return by_first_word[0]
        return None

    return guardrail


def window_start(directory: Path, logged: LoggedRun, earliest: datetime.timedelta) -> datetime.datetime:
    """Reviewers of this run started after the branch's previous run was logged, and within `earliest` of this one."""
    start = logged.ran_at - earliest
    for path in sorted(directory.glob("*.yaml")):
        if path.name >= logged.name:
            break
        try:
            earlier = read_run_log(path)
        except InvalidArgument:
            continue
        if earlier.branch == logged.branch and earlier.ran_at > start:
            start = earlier.ran_at
    return start


def render_backfill(
    backfill_uuid: str,
    logged: LoggedRun,
    cost: dict[str, Any],
    time: dict[str, int],
    today: datetime.date,
    kernel_commit: str,
    guardrail_findings: dict[str, dict[str, int]] | None = None,
) -> str:
    record: dict[str, Any] = {
        "run_log_backfill_uuid": backfill_uuid,
        "record_schema_version": RUN_LOG_BACKFILL_SCHEMA_VERSION,
        "backfills_run_log_uuid": logged.run_log_uuid,
        "backfilled": True,
        "backfilled_on": today,
        "backfilled_at_kernel_commit": kernel_commit,
        "cost": cost,
        "time": time,
    }
    if guardrail_findings is not None:
        record["findings"] = {
            slug: {verdict: guardrail_findings[slug].get(verdict, 0) for verdict in VERDICT_CLASSES} for slug in logged.ran
        }
    return HEADER + yaml.dump(record, Dumper=UTCTimeDumper, sort_keys=False, allow_unicode=True)


def backfill_path(root: Path, logged: LoggedRun) -> Path:
    return root / RUN_LOG_BACKFILL_DIRECTORY / logged.name


def write_backfill(
    root: Path,
    logged: LoggedRun,
    cost: dict[str, Any],
    time: dict[str, int],
    today: datetime.date,
    kernel_commit: str,
    mint_uuid: Callable[[], str] = mint_time_ordered_uuid,
    guardrail_findings: dict[str, dict[str, int]] | None = None,
) -> Path:
    """The backfill beside the run log; refused when the log is not a version-1 log here, or one is already written, or
    findings are given other than for each guardrail the log says ran."""
    if logged.schema_version >= 2:
        raise InvalidArgument(f"{logged.name} already records its cost: only a run logged before schema version 2 is backfilled")
    if not (root / RUN_LOG_DIRECTORY / logged.name).is_file():
        raise InvalidArgument(f"{logged.name} is not a run log in {RUN_LOG_DIRECTORY}/")
    if not cost.get("totals", {}).get("cache_read_tokens"):
        raise InvalidArgument(f"no reviewer of {logged.name} was found in the session's transcripts, so nothing is backfilled")
    if guardrail_findings is not None and set(guardrail_findings) != set(logged.ran):
        missing, unknown = sorted(set(logged.ran) - set(guardrail_findings)), sorted(set(guardrail_findings) - set(logged.ran))
        raise InvalidArgument(
            f"give each guardrail {logged.name} says ran its findings, and only those: "
            f"missing {missing or 'none'}, not run {unknown or 'none'}"
        )
    path = backfill_path(root, logged)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        create_atomically(path, render_backfill(mint_uuid(), logged, cost, time, today, kernel_commit, guardrail_findings))
    except FileExistsError:
        raise InvalidArgument(f"{path.relative_to(root)} already exists: a run is backfilled once") from None
    return path
