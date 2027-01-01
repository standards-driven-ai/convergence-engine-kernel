"""The values a record's fields hold, each checked alone: a date, a time, one line of text, a repository path, a mark's
source, a reference object (`artifact-types/registry.md` § The Record Header). Pure: no file is read."""

import datetime
import re
from collections.abc import Mapping
from typing import Any

from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.record_kinds import REFERENCE_OBJECT_FIELDS, REFERENCE_OBJECT_OPTIONAL_FIELDS, SLUG_PATTERN
from convergence_engine_kernel.versions.change_records import CHANGE_UUID_VERSION
from convergence_engine_kernel.versions.citations import read_point_problem

CAPABILITY_PATTERN = SLUG_PATTERN


CITATION_PATTERN = re.compile(r"^`?(?P<prefix>[a-z][a-z0-9-]*):(?P<slug>[a-z0-9][a-z0-9.-]*)`?$")


URL_PATTERN = re.compile(r"^https?://\S+$")


# A session's ID or address: never part of a mark, which holds the time, the member and the words.
SESSION_REFERENCE = re.compile(r"(?i)\bsession_[0-9a-z]{6,}|/sessions?/|[?&]session(?:_?id)?=")


def as_date(value: Any) -> datetime.date | None:
    if isinstance(value, datetime.date) and not isinstance(value, datetime.datetime):
        return value
    if isinstance(value, str) and len(value) == 10:
        try:
            return datetime.date.fromisoformat(value)
        except ValueError:
            return None
    return None


def is_time(value: Any) -> bool:
    if isinstance(value, datetime.datetime):
        return True
    if isinstance(value, str):
        try:
            datetime.datetime.fromisoformat(value)
        except ValueError:
            return False
        return "T" in value
    return False


def is_text(value: Any) -> bool:
    return isinstance(value, str) and value.strip() != "" and "\n" not in value.strip()


def is_repository_path(value: Any) -> bool:
    return is_text(value) and not value.startswith("/") and ".." not in value.split("/") and not URL_PATTERN.match(value)


def source_problem(value: Any) -> str | None:
    """A mark's `source` names where it was signed: a URL, a repository path, or a cited record; never a session."""
    if not is_text(value):
        return "must name, on one line, where the member signed"
    if SESSION_REFERENCE.search(value):
        return "never names a session's ID or address: a mark holds the time, the member and the words"
    if URL_PATTERN.match(value) or CITATION_PATTERN.match(value) or ("/" in value and is_repository_path(value)):
        return None
    return "must be a URL, a repository path, or a cited record (`kind:slug`), so it resolves"


def reference_object_problem(entry: Any, versions: Mapping[str, int], allowed_extra: tuple[str, ...]) -> str | None:
    allowed_keys = set(REFERENCE_OBJECT_FIELDS + REFERENCE_OBJECT_OPTIONAL_FIELDS + allowed_extra)
    if not isinstance(entry, dict) or not set(REFERENCE_OBJECT_FIELDS) <= set(entry) or not set(entry) <= allowed_keys:
        optional = REFERENCE_OBJECT_OPTIONAL_FIELDS + allowed_extra
        return f"holds exactly {', '.join(REFERENCE_OBJECT_FIELDS)}, and optionally {', '.join(optional)}"
    record_kind, record_uuid = entry["record_kind"], entry["record_uuid"]
    if record_kind not in versions:
        return f"record_kind `{record_kind}` is not a known kind ({', '.join(versions)})"
    if uuid_version(record_uuid) != versions[record_kind]:
        return f"record_uuid must be the {record_kind}'s own lowercase version {versions[record_kind]} UUID"
    if not is_text(entry["record_title"]):
        return "record_title must be the referenced record's title, on one line"
    if "section" in entry and "part" in entry:
        return "names at most one of section and part"
    for key in ("section", "part"):
        if key in entry and not is_text(entry[key]):
            return f"{key} must be one line of text"
    if "workspace_uuid" in entry and uuid_version(entry["workspace_uuid"]) != 4:
        return "workspace_uuid must be the workspace's lowercase version 4 UUID"
    if "read_after_change_uuid" in entry and uuid_version(entry["read_after_change_uuid"]) != CHANGE_UUID_VERSION:
        return "read_after_change_uuid must be the Change's lowercase version 7 UUID"
    return read_point_problem(entry)
