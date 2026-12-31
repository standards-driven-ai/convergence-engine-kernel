"""The citations a result makes and the version each names: pure functions over a document's front matter.

A citation is a reference object; it names the version it read in its own `version` (`versions.version_form`). The
read-at commit (`read_at_commit`) is retired: `engine-migrate` turns one into the version it named
(`versions.numbering`).
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.versions.version_form import VERSION_FIELD, VERSION_FORM, parsed_version

RETIRED_READ_AT_FIELD = "read_at_commit"
UNVERSIONED_KINDS = frozenset({"backlog_item"})  # a backlog item takes no version (guideline:versioning § A Document's Number)
_FULL_COMMIT = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")


@dataclass(frozen=True)
class Citation:
    field: str
    document_uuid: str
    document_title: str
    workspace_uuid: str | None
    version: str | None = None  # `v{n}` or `v{base}+{tag}`


def is_full_commit(value: Any) -> bool:
    """A full, lowercase commit hash (SHA-1 or SHA-256): the shortest unique form grows with history, so it is never used."""
    return isinstance(value, str) and bool(_FULL_COMMIT.match(value))


def _reference_objects(field: str, value: Any) -> Iterator[tuple[str, dict[str, Any]]]:
    if isinstance(value, dict) and "document_uuid" in value and "document_kind" in value:
        yield field, value
    elif isinstance(value, list):
        for item in value:
            yield from _reference_objects(field, item)


def citations_of(fields: dict[str, Any]) -> list[Citation]:
    """Every reference object in a document's front matter, with the version it names."""
    found = []
    for name, value in fields.items():
        for field, entry in _reference_objects(name, value):
            version = entry.get(VERSION_FIELD)
            found.append(
                Citation(
                    field=field,
                    document_uuid=str(entry["document_uuid"]),
                    document_title=str(entry.get("document_title", "")),
                    workspace_uuid=entry.get("workspace_uuid"),
                    version=str(version) if version else None,
                )
            )
    return found


def version_problem(entry: dict[str, Any]) -> str | None:
    """What is wrong with one reference object's version, by its form alone."""
    if RETIRED_READ_AT_FIELD in entry:
        return f"{RETIRED_READ_AT_FIELD} is retired: name the version read in {VERSION_FIELD} (`engine-migrate` writes it)"
    if VERSION_FIELD in entry and entry.get("document_kind") in UNVERSIONED_KINDS:
        return f"a {entry['document_kind']} takes no version: cite it without {VERSION_FIELD}"
    if VERSION_FIELD in entry and parsed_version(entry[VERSION_FIELD]) is None:
        return f"{VERSION_FIELD} is {VERSION_FORM}"
    return None
