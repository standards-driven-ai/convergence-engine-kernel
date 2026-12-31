"""How a citation names the version it read: pure functions over the `version` of a reference object (guideline:versioning
§ Citations).

A merged version is `v{n}`. A version a Change makes before it has merged is `v{base}+{tag}`: `base` is the number the
Change was written against, a hint only, and `tag` the end of the Change's UUID. A version 7 UUID begins with a
timestamp, so its random end tells Changes apart. Tools resolve a pending version by its tag alone. A tag is unique
among the Changes that cover the cited document; where two would share one, it takes more characters from the UUID, as
git lengthens an abbreviated hash.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

VERSION_FIELD = "version"
SHORTEST_TAG = 6
_LONGEST_TAG = 32  # a UUID's hex digits
_VERSION = re.compile(r"^v(?P<number>[1-9][0-9]*)(?:\+(?P<tag>[0-9a-f]{6,32}))?$")
VERSION_FORM = "`v{n}` for a merged version, or `v{base}+{tag}` while the Change that makes it is unmerged"


@dataclass(frozen=True)
class MergedVersion:
    number: int

    def __str__(self) -> str:
        return f"v{self.number}"


@dataclass(frozen=True)
class PendingVersion:
    base: int  # the number the Change was written against: a hint, never used to resolve
    tag: str

    def __str__(self) -> str:
        return f"v{self.base}+{self.tag}"


CitedVersion = MergedVersion | PendingVersion


def parsed_version(text: object) -> CitedVersion | None:
    """The version a citation names; None when the text is not in the version form."""
    match = _VERSION.match(text) if isinstance(text, str) else None
    if match is None:
        return None
    number = int(match.group("number"))
    return PendingVersion(number, match.group("tag")) if match.group("tag") else MergedVersion(number)


def _digits(change_uuid: str) -> str:
    return change_uuid.replace("-", "").lower()


def tag_names(change_uuid: str, tag: str) -> bool:
    """Whether a tag names this Change: the tag is the end of its UUID's digits."""
    return _digits(change_uuid).endswith(tag)


def change_tag(change_uuid: str, other_change_uuids: Iterable[str]) -> str:
    """The shortest end of a Change's UUID, six characters at least, that no other Change covering the document ends with."""
    digits = _digits(change_uuid)
    others = [_digits(other) for other in other_change_uuids if _digits(other) != digits]
    length = SHORTEST_TAG
    while length < _LONGEST_TAG and any(other.endswith(digits[-length:]) for other in others):
        length += 1
    return digits[-length:]


def changes_named(tag: str, change_uuids: Iterable[str]) -> list[str]:
    """The Changes a tag names among those given, each once."""
    return sorted({change_uuid for change_uuid in change_uuids if tag_names(change_uuid, tag)})
