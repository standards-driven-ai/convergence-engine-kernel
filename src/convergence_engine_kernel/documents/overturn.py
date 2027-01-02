"""An Assumption's overturn, kept as a mark (`artifact-types/registry.md` § Assumption, Objection and Waiver;
decision:2026-12-28-an-assumptions-overturn-is-kept-as-a-mark).

When a member asked about an Assumption answers it otherwise and the overturn is agreed, the Assumption carries
`overturned: {member_uuid, agreed: true, stated_at, applies_to_change}`: the member, the mark that the overturn was agreed,
when the member stated it, in UTC, and the Change that applies it. No words of the answer are kept. The field is declared
`attested_by_named_member`, so where members and grants govern it counts only under the member's signed statement.
"""

import datetime
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from convergence_engine_kernel.document_kinds import DocumentLocator
from convergence_engine_kernel.documents.ratify import with_mark, without_mark
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import yaml_quoted
from convergence_engine_kernel.grants.documents import fields_of
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.review.git import default_branch, file_at
from convergence_engine_kernel.utc_times import UTC_TIME_EXAMPLE, as_aware_time, is_utc, utc_text

OVERTURNED_FIELD = "overturned"
ASSUMPTION_KIND, CHANGE_KIND = "assumption", "change"
MEMBER_UUID_KEY, AGREED_KEY, STATED_AT_KEY, CHANGE_KEY = "member_uuid", "agreed", "stated_at", "applies_to_change"
OVERTURN_KEYS = (MEMBER_UUID_KEY, AGREED_KEY, STATED_AT_KEY, CHANGE_KEY)


@dataclass(frozen=True)
class Overturn:
    member_uuid: str
    stated_at: datetime.datetime
    change_uuid: str
    change_title: str


def overturn_value(overturn: Overturn) -> str:
    """The field's value, a one-line flow mapping in the order every overturn keeps. Pure."""
    change = (
        f"{{document_kind: {CHANGE_KIND}, document_uuid: {overturn.change_uuid}, document_title: {yaml_quoted(overturn.change_title)}}}"
    )
    return (
        f"{{{MEMBER_UUID_KEY}: {overturn.member_uuid}, {AGREED_KEY}: true, {STATED_AT_KEY}: {utc_text(overturn.stated_at)}, "
        f"{CHANGE_KEY}: {change}}}"
    )


def overturn_problems(value: Any, reference_problem: Callable[[Any], str | None], change_title: Callable[[str], str | None]) -> list[str]:
    """What is wrong with an `overturned` value, each as a phrase; empty when well formed. `reference_problem` checks a
    reference object's shape; `change_title` gives the title of the Change with a UUID here, or None. Pure."""
    if not isinstance(value, Mapping) or list(value) != list(OVERTURN_KEYS):
        return [f"overturned holds {', '.join(OVERTURN_KEYS)}, in that order"]
    problems = []
    if uuid_version(value[MEMBER_UUID_KEY]) != 4:
        problems.append(f"overturned.{MEMBER_UUID_KEY} is the member's version 4 UUID")
    if value[AGREED_KEY] is not True:
        problems.append(f"overturned.{AGREED_KEY} is true: the mark that the overturn was agreed")
    stated_at = as_aware_time(value[STATED_AT_KEY])
    if stated_at is None or not is_utc(stated_at):
        problems.append(f"overturned.{STATED_AT_KEY} is when the member stated it, in UTC ({UTC_TIME_EXAMPLE})")
    change = value[CHANGE_KEY]
    problem = reference_problem(change)
    if problem is not None:
        problems.append(f"overturned.{CHANGE_KEY}, a reference object, {problem}")
    elif change["document_kind"] != CHANGE_KIND:
        problems.append(f"overturned.{CHANGE_KEY} names the Change that applies the overturn")
    else:
        title = change_title(change["document_uuid"])
        if title is None:
            problems.append(f"overturned.{CHANGE_KEY} names no Change in this repository")
        elif title != change["document_title"]:
            problems.append(f"overturned.{CHANGE_KEY}'s document_title is the Change's title, `{title}`")
    return problems


def overturned_line(text: str, value: str) -> str:
    """The record with its `overturned` field written, replacing any earlier one, before the fields relating it to others."""
    return with_mark(without_mark(text, OVERTURNED_FIELD), f"{OVERTURNED_FIELD}: {value}\n")


def overturn_assumption(
    root: Path,
    document_path: str,
    member_uuid: str,
    stated_at: str,
    change_uuid: str,
    kinds: DocumentLocator,
    find_document: Callable[[Path, str], tuple[str, str] | None],
) -> Path:
    """Write the Assumption's overturn mark; InvalidArgument, writing nothing, when it cannot be written. An overturn
    merged to the default branch is sealed with the record and never replaced."""
    path = root / document_path
    located = kinds.locate(PurePosixPath(document_path))
    if located is None or located.kind.name != ASSUMPTION_KIND or not path.is_file():
        raise InvalidArgument(f"{document_path} is not an Assumption in this repository")
    if uuid_version(member_uuid) != 4:
        raise InvalidArgument(f"--member-uuid {member_uuid} is not a member's version 4 UUID")
    moment = as_aware_time(stated_at)
    if moment is None:
        raise InvalidArgument(f"--stated-at is when the member stated it, with an offset (ISO 8601, {UTC_TIME_EXAMPLE})")
    found = find_document(root, change_uuid) if uuid_version(change_uuid) is not None else None
    if found is None or found[0] != CHANGE_KIND:
        raise InvalidArgument(f"--change {change_uuid} names no Change in this repository")
    text = path.read_text(encoding="utf-8")
    if OVERTURNED_FIELD in (fields_of(text) or {}) and _merged_with_overturn(root, document_path):
        raise InvalidArgument(f"{document_path} is merged with its overturn, so it is sealed; a later record changes it")
    overturn = Overturn(member_uuid, moment.astimezone(datetime.UTC).replace(microsecond=0), change_uuid, found[1])
    path.write_text(overturned_line(text, overturn_value(overturn)), encoding="utf-8")
    return path


def remove_overturn(root: Path, document_path: str, kinds: DocumentLocator) -> Path:
    """Take off an Assumption's overturn not yet merged, for an overturn that is dropped; InvalidArgument, writing nothing,
    when it has none or its overturn is merged to the default branch, where it is sealed with the record."""
    path = root / document_path
    located = kinds.locate(PurePosixPath(document_path))
    if located is None or located.kind.name != ASSUMPTION_KIND or not path.is_file():
        raise InvalidArgument(f"{document_path} is not an Assumption in this repository")
    text = path.read_text(encoding="utf-8")
    if OVERTURNED_FIELD not in (fields_of(text) or {}):
        raise InvalidArgument(f"{document_path} carries no overturn to remove")
    if _merged_with_overturn(root, document_path):
        raise InvalidArgument(f"{document_path} is merged with its overturn, so it is sealed; a later record changes it")
    path.write_text(without_mark(text, OVERTURNED_FIELD), encoding="utf-8")
    return path


def _merged_with_overturn(root: Path, document_path: str) -> bool:
    branch = default_branch(root)
    merged = file_at(root, branch, document_path) if branch is not None else None
    return merged is not None and OVERTURNED_FIELD in (fields_of(merged) or {})
