"""Minting and reading UUIDs.

Two identity classes, each with one UUID version:

- **standing** (version 4): engines, parties and every document that stands as itself (Decisions, backlog items,
  standards, standard modules, registries). Nothing can be read from it, including when it was made.
- **time-ordered** (version 7): documents that need sorting, filtering or searching by time (events, run logs,
  Changes, occurrences). Its leading bits are the creation time.

Only this Python module mints. A person or an agent never types a UUID.
"""

import datetime
import re
import uuid
from enum import StrEnum


class IdentityClass(StrEnum):
    STANDING = "standing"
    TIME_ORDERED = "time-ordered"


UUID_VERSION_OF_CLASS = {IdentityClass.STANDING: 4, IdentityClass.TIME_ORDERED: 7}

_CANONICAL_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def mint_standing_uuid() -> str:
    return str(uuid.uuid4())


def mint_time_ordered_uuid() -> str:
    return str(uuid.uuid7())


MINTER_OF_CLASS = {IdentityClass.STANDING: mint_standing_uuid, IdentityClass.TIME_ORDERED: mint_time_ordered_uuid}


def minted_on(time_ordered_uuid: str) -> datetime.date:
    """The UTC day a version 7 UUID was minted: its leading 48 bits are milliseconds since the epoch."""
    milliseconds = uuid.UUID(time_ordered_uuid).int >> 80
    return datetime.datetime.fromtimestamp(milliseconds / 1000, tz=datetime.UTC).date()


def uuid_version(value: object) -> int | None:
    """The version of a canonical, lowercase, RFC 9562 UUID string; None for anything else."""
    if not isinstance(value, str) or not _CANONICAL_UUID.match(value):
        return None
    parsed = uuid.UUID(value)
    if parsed.variant != uuid.RFC_4122:
        return None
    return parsed.version
