"""The citations a result makes and the version each names: pure functions over a record's front matter.

A citation is a reference object. It names the version it read in its own `version` (`versions.version_form`), else it
was read at a commit: its own `read_at_commit`, else the result's, one read-at commit for the whole result with an
exception on any single citation read at another.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.versions.version_form import VERSION_FIELD, VERSION_FORM, parsed_version

READ_AT_COMMIT_FIELD = "read_at_commit"
_FULL_COMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


@dataclass(frozen=True)
class Citation:
    field: str
    record_uuid: str
    record_title: str
    workspace_uuid: str | None
    read_at_commit: str | None
    version: str | None = None  # `v{n}` or `v{base}+{tag}`; when given, no read-at commit applies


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
    """Every reference object in a record's front matter, with the version or read point that applies to it."""
    result_read_at = fields.get(READ_AT_COMMIT_FIELD)
    found = []
    for name, value in fields.items():
        for field, entry in _reference_objects(name, value):
            version = entry.get(VERSION_FIELD)
            found.append(
                Citation(
                    field=field,
                    record_uuid=str(entry["record_uuid"]),
                    record_title=str(entry.get("record_title", "")),
                    workspace_uuid=entry.get("workspace_uuid"),
                    read_at_commit=None if version else (entry.get(READ_AT_COMMIT_FIELD) or result_read_at),
                    version=str(version) if version else None,
                )
            )
    return found


def read_point_problem(entry: dict[str, Any]) -> str | None:
    """What is wrong with one reference object's version or read point, by its form alone."""
    if READ_AT_COMMIT_FIELD in entry and VERSION_FIELD in entry:
        return f"names at most one of {READ_AT_COMMIT_FIELD} and {VERSION_FIELD}"
    if READ_AT_COMMIT_FIELD in entry and not is_full_commit(entry[READ_AT_COMMIT_FIELD]):
        return f"{READ_AT_COMMIT_FIELD} must be a full, lowercase commit hash"
    if VERSION_FIELD in entry and parsed_version(entry[VERSION_FIELD]) is None:
        return f"{VERSION_FIELD} is {VERSION_FORM}"
    return None
