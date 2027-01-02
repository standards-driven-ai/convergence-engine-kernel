"""A signed statement: the file that makes a member's mark count (`guideline:members-and-grants` § Signed Statements).

Pure. A statement names its member and, for each document it covers, the digest of the document's bytes before the request
and after it (null where the document is absent), and the statement that last covered it. The member signs the
statement's exact bytes with an SSH key their member document lists; the signature sits beside it, `{statement}.sig`.
"""

import datetime
import hashlib
import re
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

STATEMENTS_DIRECTORY = "statements"
SIGNATURE_SUFFIX = ".sig"
SIGNATURE_NAMESPACE = "convergence-engine-statement"  # ssh-keygen -Y's namespace: a signature made for anything else never verifies
STATEMENT_FIELDS = ("statement_uuid", "member_uuid", "made_at", "covers")
COVERED_FIELDS = ("path", "before_sha256", "after_sha256", "previous_statement_uuid")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_STATEMENT_PATH = re.compile(r"^statements/\d{4}-\d{2}-\d{2}-\d{4}-[0-9a-f-]{36}\.yaml$")


@dataclass(frozen=True)
class CoveredDocument:
    path: str
    before_sha256: str | None  # null: the document did not exist before the request
    after_sha256: str | None  # null: the request removes it
    previous_statement_uuid: str | None  # the statement that last covered it; written now, checked once the chain is built


@dataclass(frozen=True)
class Statement:
    statement_uuid: str
    member_uuid: str
    made_at: datetime.datetime
    covers: tuple[CoveredDocument, ...]


def digest(data: bytes | None) -> str | None:
    """The SHA-256 of a document's stored bytes, or None when it does not exist."""
    return hashlib.sha256(data).hexdigest() if data is not None else None


def is_statement_path(path: str) -> bool:
    return _STATEMENT_PATH.match(path) is not None


def statement_path(statement_uuid: str, made_at: datetime.datetime) -> str:
    return f"{STATEMENTS_DIRECTORY}/{made_at.strftime('%Y-%m-%d-%H%M')}-{statement_uuid}.yaml"


def _optional_sha(value: Any, where: str) -> str | None:
    if value is None or (isinstance(value, str) and _SHA256.match(value)):
        return value
    raise MalformedDocument(f"{where} is null or a lowercase SHA-256 in hex")


def _covered(raw: Any, position: int) -> CoveredDocument:
    where = f"covers entry {position}"
    if not isinstance(raw, dict) or list(raw) != list(COVERED_FIELDS):
        raise MalformedDocument(f"{where} holds {', '.join(COVERED_FIELDS)}, in that order")
    path = raw["path"]
    if not isinstance(path, str) or not path or path.startswith("/") or ".." in path.split("/"):
        raise MalformedDocument(f"{where}: path is a repository path")
    before = _optional_sha(raw["before_sha256"], f"{where}: before_sha256")
    after = _optional_sha(raw["after_sha256"], f"{where}: after_sha256")
    if before is None and after is None:
        raise MalformedDocument(f"{where}: a document that exists neither before nor after is never covered")
    previous = raw["previous_statement_uuid"]
    if previous is not None and uuid_version(previous) != 4:
        raise MalformedDocument(f"{where}: previous_statement_uuid is null or a statement's UUID")
    return CoveredDocument(path, before, after, previous)


def parse_statement(text: str) -> Statement:
    """A statement from its text; MalformedRecord naming the first thing wrong."""
    try:
        raw = load_yaml(text)
    except YAMLError as error:
        raise MalformedDocument(f"does not parse: {str(error).splitlines()[0]}") from None
    if not isinstance(raw, dict) or list(raw) != list(STATEMENT_FIELDS):
        raise MalformedDocument(f"holds {', '.join(STATEMENT_FIELDS)}, in that order")
    if uuid_version(raw["statement_uuid"]) != 4 or uuid_version(raw["member_uuid"]) != 4:
        raise MalformedDocument("statement_uuid and member_uuid are lowercase version 4 UUIDs")
    made_at = raw["made_at"]
    if isinstance(made_at, str):
        try:
            made_at = datetime.datetime.fromisoformat(made_at)
        except ValueError:
            made_at = None
    if not isinstance(made_at, datetime.datetime) or made_at.utcoffset() != datetime.timedelta(0):
        raise MalformedDocument("made_at is a time in UTC, written with Z")
    covers = raw["covers"]
    if not isinstance(covers, list) or not covers:
        raise MalformedDocument("covers lists at least one document")
    entries = tuple(_covered(entry, position) for position, entry in enumerate(covers, start=1))
    if len({entry.path for entry in entries}) != len(entries):
        raise MalformedDocument("covers names each path once")
    return Statement(raw["statement_uuid"], raw["member_uuid"], made_at, entries)


def render_statement(statement: Statement) -> str:
    """The statement's text, in the one form the tool writes; these are the bytes the member signs."""

    def value(text: str | None) -> str:
        return "null" if text is None else text

    lines = [
        f"statement_uuid: {statement.statement_uuid}",
        f"member_uuid: {statement.member_uuid}",
        f"made_at: {statement.made_at.strftime('%Y-%m-%dT%H:%M:%SZ')}",
        "covers:",
    ]
    lines += [
        f'  - {{path: "{entry.path}", before_sha256: {value(entry.before_sha256)}, after_sha256: {value(entry.after_sha256)}, '
        f"previous_statement_uuid: {value(entry.previous_statement_uuid)}}}"
        for entry in statement.covers
    ]
    return "\n".join(lines) + "\n"
