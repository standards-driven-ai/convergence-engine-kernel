"""Reading member and grant documents from their text, wherever they were read from.

Pure: takes each document's path and text. A document too malformed to read is skipped here; lint reports what is wrong
with it through the document checks and GRANT_STATEMENTS.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.document_kinds import GRANT_KIND, MEMBER_KIND, DocumentKinds
from convergence_engine_kernel.document_scopes import SCOPE_KINDS_VOCABULARY
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.grants.model import (
    Grant,
    Mark,
    Member,
    mark_from_fields,
    parse_statements,
    statement_problems,
)
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.checks import Vocabularies, as_date, mark_problems

GRANT_VOCABULARIES = ("capabilities", "grant-effects", SCOPE_KINDS_VOCABULARY)


@dataclass(frozen=True)
class GrantVocabularies:
    capabilities: frozenset[str]
    effects: frozenset[str]
    scope_kinds: frozenset[str]

    @classmethod
    def of(cls, vocabularies: Vocabularies) -> GrantVocabularies:
        return cls(*(vocabularies.of(slug) for slug in GRANT_VOCABULARIES))

    def statement_problems(self, raw: Any) -> list[str]:
        return statement_problems(raw, self.capabilities, self.effects, self.scope_kinds)


def fields_of(text: str) -> dict[str, Any] | None:
    split = split_front_matter(text)
    return parse_front_matter(split.front_matter_text).fields if split.front_matter_text is not None else None


def read_mark(raw: Any, signed_by: str | None) -> Mark | None:
    """The chain's view of a mark, or None when the mark is absent or malformed (RATIFICATION_MARK reports it)."""
    if raw is None or mark_problems(raw, signed_by):
        return None
    ratified_on = as_date(raw["ratified_on"])
    return mark_from_fields(raw, ratified_on) if ratified_on is not None else None


def _uuids(raw: Any) -> tuple[str, ...]:
    if not isinstance(raw, list):
        return ()
    return tuple(entry["document_uuid"] for entry in raw if isinstance(entry, dict) and isinstance(entry.get("document_uuid"), str))


def grant_from_fields(path: str, fields: Mapping[str, Any], vocabularies: GrantVocabularies, signed_by: str | None) -> Grant | None:
    starts_on, expires_on = as_date(fields.get("starts_on")), as_date(fields.get("expires_on"))
    statements = fields.get("statements")
    if (
        uuid_version(fields.get("grant_uuid")) != 4
        or not isinstance(fields.get("grant_slug"), str)
        or not isinstance(fields.get("title"), str)
        or uuid_version(fields.get("member_uuid")) != 4
        or not isinstance(fields.get("basis"), str)
        or starts_on is None
        or ("expires_on" in fields and expires_on is None)
        or vocabularies.statement_problems(statements)
        or not isinstance(statements, list)
    ):
        return None
    return Grant(
        path=path,
        grant_uuid=fields["grant_uuid"],
        slug=fields["grant_slug"],
        title=fields["title"],
        member_uuid=fields["member_uuid"],
        basis=fields["basis"],
        starts_on=starts_on,
        expires_on=expires_on,
        statements=parse_statements(statements),
        mark=read_mark(fields.get("ratified"), signed_by),
        ends=_uuids(fields.get("supersedes")) + _uuids(fields.get("retires")),
    )


def member_from_fields(path: str, fields: Mapping[str, Any]) -> Member | None:
    if uuid_version(fields.get("member_uuid")) != 4 or not isinstance(fields.get("member_slug"), str):
        return None
    if not isinstance(fields.get("member_status"), str):
        return None
    return Member(
        path=path,
        member_uuid=fields["member_uuid"],
        slug=fields["member_slug"],
        status=fields["member_status"],
        left_on=as_date(fields.get("left_on")),
    )


def read_members_and_grants(
    texts: Iterable[tuple[str, str]], kinds: DocumentKinds, vocabularies: GrantVocabularies
) -> tuple[list[Grant], list[Member]]:
    """Every readable grant and member among `(path, text)` pairs, each placed in its kind by where it sits."""
    grants: list[Grant] = []
    members: list[Member] = []
    for path, text in texts:
        located = kinds.locate(PurePosixPath(path))
        if located is None or located.kind.name not in (GRANT_KIND, MEMBER_KIND):
            continue
        fields = fields_of(text)
        if fields is None:
            continue
        if located.kind.name == GRANT_KIND:
            grant = grant_from_fields(path, fields, vocabularies, located.kind.signed_by)
            if grant is not None:
                grants.append(grant)
        else:
            member = member_from_fields(path, fields)
            if member is not None:
                members.append(member)
    return grants, members
