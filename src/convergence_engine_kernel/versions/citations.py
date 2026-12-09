"""The citations a result makes and the state each was read at: pure functions over a record's front matter.

A citation is a reference object. Its read point is its own `read_at_commit`, else its `read_after_change_uuid` (a
record changed in the same request, cited by that Change), else the result's own `read_at_commit`: one read-at commit
for the whole result, with an exception on any single citation read at another.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

READ_AT_COMMIT_FIELD = "read_at_commit"
READ_AFTER_CHANGE_FIELD = "read_after_change_uuid"
_FULL_COMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


@dataclass(frozen=True)
class Citation:
    field: str
    record_uuid: str
    record_title: str
    workspace_uuid: str | None
    read_at_commit: str | None
    read_after_change_uuid: str | None


def is_full_commit(value: Any) -> bool:
    """A full, lowercase commit hash (SHA-1 or SHA-256): the shortest unique form grows with history, so it is never used."""
    return isinstance(value, str) and bool(_FULL_COMMIT.match(value))


def _reference_objects(field: str, value: Any) -> Iterator[tuple[str, dict[str, Any]]]:
    if isinstance(value, dict) and "record_uuid" in value and "record_kind" in value:
        yield field, value
    elif isinstance(value, list):
        for item in value:
            yield from _reference_objects(field, item)


def citations_of(fields: dict[str, Any]) -> list[Citation]:
    """Every reference object in a record's front matter, with the read point that applies to it."""
    result_read_at = fields.get(READ_AT_COMMIT_FIELD)
    found = []
    for name, value in fields.items():
        for field, entry in _reference_objects(name, value):
            own_change = entry.get(READ_AFTER_CHANGE_FIELD)
            own_commit = entry.get(READ_AT_COMMIT_FIELD)
            found.append(
                Citation(
                    field=field,
                    record_uuid=str(entry["record_uuid"]),
                    record_title=str(entry.get("record_title", "")),
                    workspace_uuid=entry.get("workspace_uuid"),
                    read_at_commit=None if own_change else (own_commit or result_read_at),
                    read_after_change_uuid=own_change,
                )
            )
    return found


def read_point_problem(entry: dict[str, Any]) -> str | None:
    """What is wrong with one reference object's read point, by its form alone."""
    if READ_AT_COMMIT_FIELD in entry and READ_AFTER_CHANGE_FIELD in entry:
        return f"names at most one of {READ_AT_COMMIT_FIELD} and {READ_AFTER_CHANGE_FIELD}"
    if READ_AT_COMMIT_FIELD in entry and not is_full_commit(entry[READ_AT_COMMIT_FIELD]):
        return f"{READ_AT_COMMIT_FIELD} must be a full, lowercase commit hash"
    return None
