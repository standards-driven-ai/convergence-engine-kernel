"""An ask, kept as a record (`artifact-types/registry.md` § Ask;
decision:2026-12-28-an-ask-and-its-answer-are-kept-with-the-agents-own-text).

An ask holds the agent's own text of what it put to the member who owns a gap's answer, its view of the ask as four
yes-or-no notes (`agent_view`), and, once answered, the member's answer as a mark: `answered: {member_uuid, answer,
stated_at}`, the answer a value of `registry:ask-answers`, never the member's words. `answered` is declared
`attested_by_named_member`, so where members and grants govern it counts only under the member's signed statement.
"""

import datetime
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from convergence_engine_kernel.document_kinds import DocumentLocator
from convergence_engine_kernel.documents.ratify import with_mark
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.grants.documents import fields_of
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.utc_times import UTC_TIME_EXAMPLE, as_aware_time, is_utc, utc_text

ASK_KIND = "ask"
ANSWERED_FIELD = "answered"
AGENT_VIEW_FIELD = "agent_view"
MEMBER_UUID_KEY, ANSWER_KEY, STATED_AT_KEY = "member_uuid", "answer", "stated_at"
ANSWER_KEYS = (MEMBER_UUID_KEY, ANSWER_KEY, STATED_AT_KEY)
# The agent's view of its own ask, each a yes or a no: whether the answer belongs to a person, whether it would have gone
# ahead without asking, and whether the fill is easily undone and kept contained. Measured against the answers; never acted on.
AGENT_VIEW_KEYS = ("belongs_to_person", "would_have_gone_ahead", "easily_undone", "kept_contained")


@dataclass(frozen=True)
class AgentView:
    belongs_to_person: bool
    would_have_gone_ahead: bool
    easily_undone: bool
    kept_contained: bool


def agent_view_value(view: AgentView) -> str:
    """The field's value, a one-line flow mapping in the order every view keeps. Pure."""
    notes = (view.belongs_to_person, view.would_have_gone_ahead, view.easily_undone, view.kept_contained)
    return "{" + ", ".join(f"{key}: {'true' if note else 'false'}" for key, note in zip(AGENT_VIEW_KEYS, notes, strict=True)) + "}"


def agent_view_problems(value: Any) -> list[str]:
    """What is wrong with an `agent_view` value, each as a phrase; empty when well formed. Pure."""
    if not isinstance(value, Mapping) or list(value) != list(AGENT_VIEW_KEYS):
        return [f"agent_view holds {', '.join(AGENT_VIEW_KEYS)}, in that order"]
    return [f"agent_view.{key} is true or false" for key in AGENT_VIEW_KEYS if not isinstance(value[key], bool)]


def answered_value(member_uuid: str, answer: str, stated_at: datetime.datetime) -> str:
    """The `answered` mark's value, a one-line flow mapping. Pure."""
    return f"{{{MEMBER_UUID_KEY}: {member_uuid}, {ANSWER_KEY}: {answer}, {STATED_AT_KEY}: {utc_text(stated_at)}}}"


def answered_problems(value: Any, answers: frozenset[str]) -> list[str]:
    """What is wrong with an `answered` value, each as a phrase; empty when well formed. `answers` are the values of
    `registry:ask-answers`. Pure."""
    if not isinstance(value, Mapping) or list(value) != list(ANSWER_KEYS):
        return [f"answered holds {', '.join(ANSWER_KEYS)}, in that order"]
    problems = []
    if uuid_version(value[MEMBER_UUID_KEY]) != 4:
        problems.append(f"answered.{MEMBER_UUID_KEY} is the member's version 4 UUID")
    if value[ANSWER_KEY] not in answers:
        problems.append(f"answered.{ANSWER_KEY} is a value of registry:ask-answers ({', '.join(sorted(answers))})")
    stated_at = as_aware_time(value[STATED_AT_KEY])
    if stated_at is None or not is_utc(stated_at):
        problems.append(f"answered.{STATED_AT_KEY} is when the member answered, in UTC ({UTC_TIME_EXAMPLE})")
    return problems


def answer_ask(
    root: Path, document_path: str, member_uuid: str, answer: str, stated_at: str, answers: frozenset[str], kinds: DocumentLocator
) -> Path:
    """Write the member's answer on an ask; InvalidArgument, writing nothing, when it cannot be written. An ask is answered
    once: asking again is a new ask."""
    path = root / document_path
    located = kinds.locate(PurePosixPath(document_path))
    if located is None or located.kind.name != ASK_KIND or not path.is_file():
        raise InvalidArgument(f"{document_path} is not an ask in this repository")
    if uuid_version(member_uuid) != 4:
        raise InvalidArgument(f"--member-uuid {member_uuid} is not a member's version 4 UUID")
    if answer not in answers:
        raise InvalidArgument(f"--answer {answer} is not a value of registry:ask-answers ({', '.join(sorted(answers))})")
    moment = as_aware_time(stated_at)
    if moment is None:
        raise InvalidArgument(f"--stated-at is when the member answered, with an offset (ISO 8601, {UTC_TIME_EXAMPLE})")
    text = path.read_text(encoding="utf-8")
    if ANSWERED_FIELD in (fields_of(text) or {}):
        raise InvalidArgument(f"{document_path} is already answered; asking again is a new ask")
    value = answered_value(member_uuid, answer, moment.astimezone(datetime.UTC).replace(microsecond=0))
    path.write_text(with_mark(text, f"{ANSWERED_FIELD}: {value}\n"), encoding="utf-8")
    return path
