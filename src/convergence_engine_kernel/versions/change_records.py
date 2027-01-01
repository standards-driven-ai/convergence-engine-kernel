"""Reading a Change record and placing it: pure functions over text and UUIDs.

A Change record lives in `changes/{YYYY}/{MM}/{DD}/`, the UTC day its time-ordered UUID was minted, so no folder
grows past one day of Changes and the folder is worked out from the UUID alone. It declares each document it covers in
`covers_documents`, each with an `effect`; each version of a document lists its Changes with their effects, and only `altered`
puts a citation out of date.
"""

import datetime
import uuid
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.identity import uuid_version

CHANGE_RECORDS_DIRECTORY = "changes"
CHANGE_UUID_FIELD = "change_uuid"
COVERS_FIELD = "covers_documents"
ALTERING_EFFECT = "altered"
CORRECTING_EFFECT = "corrected"  # a fix that changes no ruling: a new version, never a citation out of date
MIGRATING_EFFECT = "migrated"  # a mechanical rewrite by a migration: a new version, never a citation out of date
# registry:change-effects holds every effect; `altered`, `corrected` and `migrated` are read for their meaning
EFFECTS_VOCABULARY = "change-effects"
MEMBER_REQUEST = "member-request"  # registry:change-origins: the one origin a request_uuid goes with
CHANGE_UUID_VERSION = 7


@dataclass(frozen=True)
class CoveredDocument:
    document_uuid: str
    effect: str


@dataclass(frozen=True)
class ChangeDeclaration:
    change_uuid: str
    covered: tuple[CoveredDocument, ...]


def minted_at(time_ordered_uuid: str) -> datetime.datetime:
    """When a version 7 UUID was minted: its leading 48 bits, milliseconds since the epoch, in UTC."""
    milliseconds = uuid.UUID(time_ordered_uuid).int >> 80
    return datetime.datetime.fromtimestamp(milliseconds / 1000, tz=datetime.UTC)


def change_record_folder(change_uuid: str) -> str:
    """The folder a Change record lives in: `changes/{YYYY}/{MM}/{DD}`, the UTC day its UUID was minted."""
    day = minted_at(change_uuid)
    return f"{CHANGE_RECORDS_DIRECTORY}/{day:%Y}/{day:%m}/{day:%d}"


def is_change_record_path(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return len(parts) >= 2 and parts[0] == CHANGE_RECORDS_DIRECTORY and path.endswith(".md")


def front_matter_fields(text: str) -> dict[str, Any] | None:
    front_matter = split_front_matter(text).front_matter_text
    return None if front_matter is None else parse_front_matter(front_matter).fields


def document_uuid_of(text: str) -> str | None:
    """A document's own UUID: the value of its first front-matter field when that field ends `_uuid`."""
    fields = front_matter_fields(text)
    if not fields:
        return None
    name, value = next(iter(fields.items()))
    return value if name.endswith("_uuid") and uuid_version(value) is not None else None


def change_declaration(text: str) -> ChangeDeclaration | None:
    """What a Change record declares; None when the text is not a Change record."""
    fields = front_matter_fields(text)
    if not fields or uuid_version(fields.get(CHANGE_UUID_FIELD)) != CHANGE_UUID_VERSION:
        return None
    covered = []
    for entry in fields.get(COVERS_FIELD) or []:
        if isinstance(entry, dict) and uuid_version(entry.get("document_uuid")) is not None and isinstance(entry.get("effect"), str):
            covered.append(CoveredDocument(document_uuid=entry["document_uuid"], effect=entry["effect"]))
    return ChangeDeclaration(change_uuid=fields[CHANGE_UUID_FIELD], covered=tuple(covered))


def misplaced_change_record(path: str, change_uuid: str) -> str | None:
    """Why a Change record's path is wrong for its UUID, or None when it sits in its day's folder."""
    expected = change_record_folder(change_uuid)
    actual = str(PurePosixPath(path).parent)
    return None if actual == expected else f"lives in {actual}/, but the day its UUID was minted puts it in {expected}/"
