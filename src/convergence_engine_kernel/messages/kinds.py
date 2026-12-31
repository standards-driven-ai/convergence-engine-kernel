"""The message kinds and each kind's fixed fields, read from their one home: `registry:message-kinds` names the kinds and
who sends each; `pattern:engine-message` § Fixed Fields by Kind names each kind's fields. Pure once read."""

import re
from collections.abc import Mapping
from dataclasses import dataclass

from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.kernel_data import read_kernel_file
from convergence_engine_kernel.markdown import backticked_rows, section_text

MESSAGE_KINDS_REGISTRY = "registries/message-kinds.md"
ENGINE_MESSAGE_PATTERN = "patterns/data-shape/engine-message.md"
FIXED_FIELDS_SECTION = "Fixed Fields by Kind"
SHAPE_PART_LEVEL = 3  # each part of the message's shape is a `###` heading under the pattern's Shape
ALWAYS_GIVEN = "always"
ANY_VALUE = "any"
ENGINE = "engine"
STEWARD = "steward"
SENDERS = frozenset({ENGINE, STEWARD})
HEADER_FIELDS_A_SESSION_GIVES = frozenset({"ask", "reply_to"})  # a fixed field of this name is given in the header

_BACKTICKED = re.compile(r"`([^`]+)`")


@dataclass(frozen=True)
class FixedField:
    name: str
    always_given: bool
    values: tuple[str, ...]  # the values it may take; empty when any text will do
    says: str

    @property
    def is_header_field(self) -> bool:
        return self.name in HEADER_FIELDS_A_SESSION_GIVES


@dataclass(frozen=True)
class MessageKind:
    kind: str
    senders: frozenset[str]  # who may send it: `engine`, `steward`, or both
    fixed_fields: tuple[FixedField, ...]

    def is_sent_by(self, sender: str) -> bool:
        return sender in self.senders

    @property
    def senders_named(self) -> str:
        return " or the ".join(sorted(self.senders))


def _backticked(cell: str) -> str | None:
    match = _BACKTICKED.fullmatch(cell)
    return match.group(1) if match else None


def senders_of_kinds(registry_body: str) -> dict[str, frozenset[str]]:
    """Each kind's senders, from the registry's rows: `| value | sent by | … |`, the senders separated by commas."""
    senders: dict[str, frozenset[str]] = {}
    for row in backticked_rows(registry_body):
        kind = _backticked(row[0])
        named = [sender.strip() for sender in row[1].split(",")] if len(row) > 1 else []
        if kind is None or not named or not set(named) <= SENDERS or len(set(named)) != len(named):
            raise MalformedDocument(
                f"{MESSAGE_KINDS_REGISTRY}: the row {row!r} does not name a kind and its senders (engine, steward, or both)"
            )
        senders[kind] = frozenset(named)
    if not senders:
        raise MalformedDocument(f"{MESSAGE_KINDS_REGISTRY} lists no kinds")
    return senders


def fixed_fields_of_kinds(pattern_body: str) -> dict[str, list[FixedField]]:
    """Each kind's fixed fields, in order, from the pattern's table: `| kind | field | given | values | says |`."""
    section = section_text(pattern_body, FIXED_FIELDS_SECTION, SHAPE_PART_LEVEL)
    if section is None:
        raise MalformedDocument(f"{ENGINE_MESSAGE_PATTERN} has no § {FIXED_FIELDS_SECTION}")
    fields: dict[str, list[FixedField]] = {}
    for row in backticked_rows(section):
        kind, name = _backticked(row[0]), _backticked(row[1]) if len(row) == 5 else None
        if kind is None or name is None:
            raise MalformedDocument(
                f"{ENGINE_MESSAGE_PATTERN} § {FIXED_FIELDS_SECTION}: the row {row!r} is not kind, field, given, values, says"
            )
        values = () if row[3] == ANY_VALUE else tuple(_BACKTICKED.findall(row[3]))
        fields.setdefault(kind, []).append(FixedField(name, row[2] == ALWAYS_GIVEN, values, row[4]))
    return fields


def message_kinds_from(registry_text: str, pattern_text: str) -> Mapping[str, MessageKind]:
    senders = senders_of_kinds(split_front_matter(registry_text).body)
    fields = fixed_fields_of_kinds(split_front_matter(pattern_text).body)
    unknown = sorted(set(fields) - set(senders))
    if unknown:
        raise MalformedDocument(f"{ENGINE_MESSAGE_PATTERN} gives fixed fields for kinds the registry does not list: {', '.join(unknown)}")
    return {kind: MessageKind(kind, senders_of_kind, tuple(fields.get(kind, ()))) for kind, senders_of_kind in senders.items()}


def message_kinds() -> Mapping[str, MessageKind]:
    """The kinds as the kernel this engine pins declares them."""
    return message_kinds_from(read_kernel_file(MESSAGE_KINDS_REGISTRY), read_kernel_file(ENGINE_MESSAGE_PATTERN))
