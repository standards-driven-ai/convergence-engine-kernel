"""Who raised an objection an agent recorded (`artifact-types/registry.md` § Assumption, Objection and Waiver;
decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model).

A member may state an objection to an agent, which records it for them. The objection's `recorded_by` is then the agent's
form, which an agent always writes, and `raised: {member_uuid, stated_at}` names the member who raised it and when they
stated it, in UTC. The field is declared `attested_by_named_member`, so where members and grants govern it counts only
under the member's signed statement. A member who records their own objection is named in `recorded_by` and writes no
`raised`.
"""

import datetime
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.records.recorded_by import AGENT_DEFINITION_KEY, MEMBER_UUID_KEY, MadeByAgent, RecordedBy
from convergence_engine_kernel.utc_times import UTC_TIME_EXAMPLE, as_aware_time, is_utc, utc_text

RAISED_FIELD = "raised"
STATED_AT_KEY = "stated_at"
RAISED_KEYS = (MEMBER_UUID_KEY, STATED_AT_KEY)


@dataclass(frozen=True)
class RaisedBy:
    member_uuid: str
    stated_at: datetime.datetime


def raised_value(raised: RaisedBy) -> str:
    """The field's value, a one-line flow mapping in the order every one keeps. Pure."""
    return f"{{{MEMBER_UUID_KEY}: {raised.member_uuid}, {STATED_AT_KEY}: {utc_text(raised.stated_at)}}}"


def raised_by_given(recorded_by: RecordedBy, member_uuid: str | None, stated_at: str | None) -> RaisedBy | None:
    """Who raised the objection being created: required, member and time, when an agent records it; refused when a member
    records their own, whom `recorded_by` already names. Pure."""
    if not isinstance(recorded_by, MadeByAgent):
        if member_uuid is not None or stated_at is not None:
            raise InvalidArgument(
                "--raised-by and --stated-at name the member an agent records an objection for; a member's own names them"
            )
        return None
    if member_uuid is None or stated_at is None:
        raise InvalidArgument(
            "an agent records an objection only for a member: give --raised-by, the member's UUID, and --stated-at, when they stated it"
        )
    if uuid_version(member_uuid) != 4:
        raise InvalidArgument(f"--raised-by {member_uuid} is not a member's version 4 UUID")
    moment = as_aware_time(stated_at)
    if moment is None:
        raise InvalidArgument(f"--stated-at is when the member stated it, with an offset (ISO 8601, {UTC_TIME_EXAMPLE})")
    return RaisedBy(member_uuid, moment.astimezone(datetime.UTC))


def raised_problems(value: Any, recorded_by: Any, raised_on: Any) -> list[str]:
    """What is wrong with an objection's `raised` (None where it has none), given its `recorded_by` and `raised_on`; empty
    when right. An agent's record names the member it raised it for; a member's own names none. Pure."""
    by_agent = isinstance(recorded_by, Mapping) and AGENT_DEFINITION_KEY in recorded_by
    by_member = isinstance(recorded_by, Mapping) and MEMBER_UUID_KEY in recorded_by
    if value is None:
        return [f"an objection an agent recorded names the member who raised it in {RAISED_FIELD}"] if by_agent else []
    if by_member:
        return [f"a member's own objection names them in recorded_by, and holds no {RAISED_FIELD}"]
    if not isinstance(value, Mapping) or list(value) != list(RAISED_KEYS):
        return [f"{RAISED_FIELD} holds {', '.join(RAISED_KEYS)}, in that order"]
    problems = []
    if uuid_version(value[MEMBER_UUID_KEY]) != 4:
        problems.append(f"{RAISED_FIELD}.{MEMBER_UUID_KEY} is the member's version 4 UUID")
    stated_at = as_aware_time(value[STATED_AT_KEY])
    if stated_at is None or not is_utc(stated_at):
        problems.append(f"{RAISED_FIELD}.{STATED_AT_KEY} is when the member stated it, in UTC ({UTC_TIME_EXAMPLE})")
    elif isinstance(raised_on, datetime.date) and stated_at.date() != raised_on:
        problems.append(f"{RAISED_FIELD}.{STATED_AT_KEY} falls on raised_on, {raised_on.isoformat()}")
    return problems
