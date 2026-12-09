"""Composing a message: checking a session's draft against its kind, and writing and reading the message file. Pure.

A message file is YAML front matter (the header, `pattern:engine-message` § The Header) and a Markdown body.
"""

import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import yaml

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.messages.kinds import MessageKind
from convergence_engine_kernel.utc_times import UTCTimeDumper

TO_STEWARD = "to-steward"
TO_ENGINE = "to-engine"
PASSED = "passed"
FAILED = "failed"
IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")  # a request's or an ask's identifier: a UUID or a slug


@dataclass(frozen=True)
class MessageDraft:
    """What a session supplies: everything else in the header is the tool's."""

    kind: str
    fields: Mapping[str, str]
    body: str
    ask: str | None = None
    reply_to: str | None = None


@dataclass(frozen=True)
class FramingAnswer:
    revision: int  # 0 for the message as first drafted
    is_yes: bool
    answered_by: str  # `service` or `review-agent`
    model: str
    seconds: float


@dataclass(frozen=True)
class EngineMessageHeader:
    message_uuid: str
    request: str | None  # None only in the outbox, where no steward named a request
    engine: str
    sequence: int
    sent_at: datetime.datetime
    framing_answers: tuple[FramingAnswer, ...]

    @property
    def framing_check(self) -> str:
        return framing_check_of(self.framing_answers)


def framing_check_of(answers: tuple[FramingAnswer, ...]) -> str:
    """`passed` when the last answer is yes; `failed` when the revisions ran out on a no."""
    return PASSED if answers and answers[-1].is_yes else FAILED


def draft_refusals(draft: MessageDraft, kind: MessageKind | None, sender: str) -> list[str]:
    """Why the draft cannot be sent, from the first stage that fails: kind, presence, values, identifiers; empty when it can."""
    if kind is None:
        return [f"`{draft.kind}` is not a kind in registry:message-kinds"]
    if not kind.is_sent_by(sender):
        return [f"a `{draft.kind}` is sent by the {kind.senders_named}, not by the {sender}"]
    named = {field.name for field in kind.fixed_fields}
    header_given = {"ask": draft.ask, "reply_to": draft.reply_to}
    missing = [
        field.name
        for field in kind.fixed_fields
        if field.always_given and not (header_given[field.name] if field.is_header_field else draft.fields.get(field.name, "").strip())
    ]
    presence = [f"the fixed field `{name}` is missing" for name in missing]
    presence += [f"`{name}` is not a fixed field of `{draft.kind}`" for name in draft.fields if name not in named or name in header_given]
    if not draft.body.strip():
        presence.append("the body is empty")
    if presence:
        return presence
    values = [
        f"`{field.name}` is one of {', '.join(field.values)}, not `{draft.fields[field.name]}`"
        for field in kind.fixed_fields
        if field.values and field.name in draft.fields and draft.fields[field.name] not in field.values
    ]
    if values:
        return values
    identifiers = []
    if draft.ask is not None and not IDENTIFIER.match(draft.ask):
        identifiers.append(f"the ask `{draft.ask}` is not an identifier (a UUID or a slug)")
    if draft.reply_to is not None and uuid_version(draft.reply_to) is None:
        identifiers.append(f"reply_to `{draft.reply_to}` is not a message's UUID")
    return identifiers


def require_sendable(draft: MessageDraft, kind: MessageKind | None, sender: str) -> None:
    refusals = draft_refusals(draft, kind, sender)
    if refusals:
        raise InvalidArgument("; ".join(refusals))


def draft_as_judged(draft: MessageDraft) -> str:
    """The parts of the message a session wrote, as the framing check reads them."""
    supplied: dict[str, Any] = {"kind": draft.kind}
    supplied |= {name: value for name, value in (("ask", draft.ask), ("reply_to", draft.reply_to)) if value is not None}
    supplied["fields"] = dict(draft.fields)
    return f"{_yaml(supplied)}\n{draft.body.strip()}\n"


def _yaml(mapping: Mapping[str, Any]) -> str:
    return yaml.dump(dict(mapping), Dumper=UTCTimeDumper, sort_keys=False, allow_unicode=True, default_flow_style=False, width=120)


def engine_message_text(draft: MessageDraft, header: EngineMessageHeader) -> str:
    """The message file an engine sends, its header in the order `pattern:engine-message` § The Header lists it."""
    fields: dict[str, Any] = {
        "message_uuid": header.message_uuid,
        "request": header.request,
        "ask": draft.ask,
        "engine": header.engine,
        "direction": TO_STEWARD,
        "sequence": header.sequence,
        "kind": draft.kind,
        "reply_to": draft.reply_to,
        "authentication": "",
        "framing_check": header.framing_check,
        "framing_check_answers": [
            {
                "revision": answer.revision,
                "answer": "yes" if answer.is_yes else "no",
                "answered_by": answer.answered_by,
                "model": answer.model,
                "seconds": round(answer.seconds, 3),
            }
            for answer in header.framing_answers
        ],
        "fields": dict(draft.fields),
        "sent_at": header.sent_at,
    }
    return f"---\n{_yaml({key: value for key, value in fields.items() if value is not None})}---\n\n{draft.body.strip()}\n"


class UnreadableMessage(InvalidArgument):
    """A message file whose header cannot be read."""


def read_message(text: str) -> tuple[dict[str, Any], str]:
    """(the header, the body) of a message file; raises UnreadableMessage when the header is missing or not a mapping."""
    split = split_front_matter(text)
    if split.front_matter_text is None:
        raise UnreadableMessage("it has no header")
    parsed = parse_front_matter(split.front_matter_text)
    if parsed.fields is None:
        raise UnreadableMessage(f"its header does not parse: {parsed.error}")
    return parsed.fields, split.body.strip()
