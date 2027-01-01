"""A ratification mark: a member's approval of a record or of a permission, its shape checked and read as a value
(`guideline:members-and-grants` § Ratifying a Record)."""

import datetime
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.grants.model import covered_as_problems
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.migrations.steps import OLDER_SHAPE_HINT
from convergence_engine_kernel.record_fields import CAPABILITY_PATTERN, as_date, reference_object_problem, source_problem
from convergence_engine_kernel.record_kinds import (
    GRANT_KIND,
    GRANT_UUID_VERSION,
    RATIFIED_COVERAGE_FIELD,
    RATIFIED_FIELDS,
    RATIFIED_GRANT_FIELD,
    RATIFIED_SOURCE_FIELD,
    RATIFIED_STATEMENT_FIELD,
    RETIRED_MARK_FIELDS,
)
from convergence_engine_kernel.utc_times import UTC_TIME_EXAMPLE, as_aware_time


@dataclass(frozen=True)
class RatificationMark:
    """A member's approval: of a record (`ratified`) or of a permission (such as a review configuration's)."""

    member_uuid: str
    capability: str
    grant: Mapping[str, Any] | None
    ratified_on: datetime.date
    source: str | None
    stated_at: datetime.datetime | None = None
    covered_as: Mapping[str, Any] | None = None


def mark_problems(mark: Any, capability: str | None) -> list[str]:
    """What is wrong with a mark, each as a phrase; empty when it is well formed.

    `{member_uuid, capability, ratified_on, source}`; in a workspace also `grant` and `covered_as`, together. A mark made by the
    member stating the approval to an agent holds `stated_at` (the statement's time, in UTC) in place of `source`; signing
    later proves it. No mark names a session or keeps the member's words.
    """
    allowed = {*RATIFIED_FIELDS, RATIFIED_GRANT_FIELD, RATIFIED_SOURCE_FIELD, RATIFIED_STATEMENT_FIELD, RATIFIED_COVERAGE_FIELD}
    if isinstance(mark, dict) and (retired := [name for name in RETIRED_MARK_FIELDS if name in mark]):
        return [f"{', '.join(retired)} is no longer recorded: a mark keeps no words of the approval;{OLDER_SHAPE_HINT}"]
    if not isinstance(mark, dict) or not set(RATIFIED_FIELDS) <= set(mark) or not set(mark) <= allowed:
        return [
            f"holds exactly {', '.join(RATIFIED_FIELDS)}; in a workspace, {RATIFIED_GRANT_FIELD} with {RATIFIED_COVERAGE_FIELD}; "
            f"and {RATIFIED_SOURCE_FIELD}, "
            f"or for a stated approval {RATIFIED_STATEMENT_FIELD}"
        ]
    problems = []
    if uuid_version(mark["member_uuid"]) != 4:
        problems.append("member_uuid must be the member's lowercase version 4 UUID")
    if not isinstance(mark["capability"], str) or not CAPABILITY_PATTERN.match(mark["capability"]):
        problems.append("capability names one capability (lowercase words joined by hyphens)")
    elif capability is not None and mark["capability"] != capability:
        problems.append(f"capability must be `{capability}`, not `{mark['capability']}`")
    has_grant = RATIFIED_GRANT_FIELD in mark
    grant = mark.get(RATIFIED_GRANT_FIELD)
    if has_grant and grant is None:
        problems.append(f"grant is left out when the mark names none, never null;{OLDER_SHAPE_HINT}")
    elif has_grant and (grant_problem := reference_object_problem(grant, {GRANT_KIND: GRANT_UUID_VERSION}, ())):
        problems.append(f"grant is a reference object to a grant that {grant_problem}")
    elif has_grant != (RATIFIED_COVERAGE_FIELD in mark):
        problems.append(f"{RATIFIED_COVERAGE_FIELD} is recorded exactly when the mark names a grant")
    elif grant is not None:
        problems.extend(covered_as_problems(mark[RATIFIED_COVERAGE_FIELD]))
    ratified_on = as_date(mark["ratified_on"])
    if ratified_on is None:
        problems.append("ratified_on must be a date (YYYY-MM-DD)")
    stated = RATIFIED_STATEMENT_FIELD in mark
    if stated and RATIFIED_SOURCE_FIELD in mark:
        problems.append(f"a stated approval records {RATIFIED_STATEMENT_FIELD}, not {RATIFIED_SOURCE_FIELD}")
    elif not stated and RATIFIED_SOURCE_FIELD not in mark:
        problems.append(f"{RATIFIED_SOURCE_FIELD} names where the member signed, unless the approval was stated")
    elif RATIFIED_SOURCE_FIELD in mark and (problem := source_problem(mark[RATIFIED_SOURCE_FIELD])):
        problems.append(f"{RATIFIED_SOURCE_FIELD} {problem}")
    if stated:
        problems.extend(_statement_problems(mark[RATIFIED_STATEMENT_FIELD], ratified_on))
    return problems


def _statement_problems(raw_stated_at: Any, ratified_on: datetime.date | None) -> list[str]:
    stated_at = as_aware_time(raw_stated_at)
    if stated_at is None:
        return [f"stated_at must be a date and time in UTC (ISO 8601, {UTC_TIME_EXAMPLE})"]
    if ratified_on is not None and stated_at.astimezone(datetime.UTC).date() != ratified_on:
        return ["stated_at falls on ratified_on, both in UTC"]
    return []


def ratification_mark(mark: dict[str, Any]) -> RatificationMark:
    """The mark as a value; call only on a mark `mark_problems` found nothing wrong with."""
    stated_at = as_aware_time(mark.get("stated_at"))
    ratified_on = as_date(mark["ratified_on"])
    if ratified_on is None:
        raise ValueError("ratification_mark needs a mark mark_problems accepted")
    return RatificationMark(
        mark["member_uuid"],
        mark["capability"],
        mark.get(RATIFIED_GRANT_FIELD),
        ratified_on,
        mark.get(RATIFIED_SOURCE_FIELD),
        stated_at,
        mark.get(RATIFIED_COVERAGE_FIELD),
    )
