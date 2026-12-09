"""engine-signal's use-cases: send a message (with its framing check and the two-revision limit), record a review
agent's answer, list unread mail, acknowledge or defer a message, and wait for mail.

The queue is found from what the steward set when it started the session (`STEWARD_MESSAGE_QUEUE`, the queue's address,
and `STEWARD_REQUEST_ID`); no caller names a path or a host. With neither set there is no steward, and a sent message is
kept in the engine's git-ignored outbox for the person to carry.
"""

import datetime
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.messages.compose import (
    IDENTIFIER,
    TO_ENGINE,
    TO_STEWARD,
    EngineMessageHeader,
    FramingAnswer,
    MessageDraft,
    UnreadableMessage,
    draft_as_judged,
    engine_message_text,
    framing_check_of,
    read_message,
    require_sendable,
)
from convergence_engine_kernel.messages.drafts import (
    AWAITING_REVIEW_AGENT,
    AWAITING_REVISION,
    OUTBOX,
    StoredDraft,
    load_draft,
    prompt_path,
    remove_draft,
    save_draft,
)
from convergence_engine_kernel.messages.framing_check import (
    MAXIMUM_REVISIONS,
    REVIEW_AGENT,
    framing_request,
    framing_standard,
    review_agent_prompt,
)
from convergence_engine_kernel.messages.framing_service import FramingService, LeftToReviewAgent
from convergence_engine_kernel.messages.kinds import ENGINE, STEWARD, MessageKind
from convergence_engine_kernel.messages.transport import DirectoryQueue, MessageTransport, StoredMessage, StreamAddress, transport_at
from convergence_engine_kernel.record_kinds import ENGINE_IDENTITY_FILE
from convergence_engine_kernel.tool_commands import runnable
from convergence_engine_kernel.utc_times import UTCTimeDumper
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

QUEUE_VARIABLE = "STEWARD_MESSAGE_QUEUE"
REQUEST_VARIABLE = "STEWARD_REQUEST_ID"
OUTBOX_REQUEST = "no-request"  # the outbox's directory for messages no steward has a request for
ACTED_ON = "acted-on"
DEFERRED = "deferred"
REJECTED = "rejected"
STALE_EPOCH = "its holder epoch {epoch} is older than {newest}, the newest seen for this request: a replaced steward session sent it"


@dataclass(frozen=True)
class SignalSession:
    root: Path
    engine: str
    request: str | None  # None when no steward started this session
    transport: MessageTransport
    now: Callable[[], datetime.datetime]
    mint: Callable[[], str]  # a time-ordered UUID

    @property
    def has_steward(self) -> bool:
        return self.request is not None


@dataclass(frozen=True)
class Sent:
    message_uuid: str
    sequence: int
    framing_check: str
    kept_in_outbox: bool


@dataclass(frozen=True)
class ReviseFirst:
    draft_uuid: str
    revision: int  # the revision the check just answered no for
    revisions_left: int


@dataclass(frozen=True)
class OwedToReviewAgent:
    draft_uuid: str
    prompt: Path
    reason: str


SendOutcome = Sent | ReviseFirst | OwedToReviewAgent


def engine_slug(root: Path) -> str:
    path = root / ENGINE_IDENTITY_FILE
    try:
        identity = load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else None
    except YAMLError:
        identity = None
    slug = identity.get("engine_slug") if isinstance(identity, dict) else None
    if not isinstance(slug, str) or not IDENTIFIER.match(slug):
        raise InvalidArgument(f"{path} names no engine_slug; engine-signal runs in an engine's checkout")
    return slug


def signal_session(
    root: Path, environment: Mapping[str, str], now: Callable[[], datetime.datetime], mint: Callable[[], str]
) -> SignalSession:
    """The session's queue, from what the steward set; the outbox when it set neither, refused when it set only one."""
    queue, request = environment.get(QUEUE_VARIABLE), environment.get(REQUEST_VARIABLE)
    engine = engine_slug(root)
    if not queue and not request:
        return SignalSession(root, engine, None, DirectoryQueue(root / OUTBOX), now, mint)
    if not queue or not request:
        raise InvalidArgument(f"the steward sets both {QUEUE_VARIABLE} and {REQUEST_VARIABLE} or neither; only one is set")
    if not IDENTIFIER.match(request):
        raise InvalidArgument(f"{REQUEST_VARIABLE} `{request}` is not a request's identifier")
    return SignalSession(root, engine, request, transport_at(queue), now, mint)


def _stream(session: SignalSession, direction: str) -> StreamAddress:
    return StreamAddress(session.request or OUTBOX_REQUEST, session.engine, direction)


def _deliver(session: SignalSession, draft: MessageDraft, answers: tuple[FramingAnswer, ...]) -> Sent:
    message_uuid = session.mint()

    def render(sequence: int) -> str:
        header = EngineMessageHeader(message_uuid, session.request, session.engine, sequence, session.now(), answers)
        return engine_message_text(draft, header)

    stored = session.transport.append_message(_stream(session, TO_STEWARD), message_uuid, render)
    return Sent(message_uuid, stored.sequence, framing_check_of(answers), not session.has_steward)


def _settle(session: SignalSession, stored: StoredDraft, answer: FramingAnswer) -> Sent | ReviseFirst:
    """Send on a yes, or on a no once the revisions are spent (framing_check: failed); otherwise ask for a revision."""
    answers = (*stored.answers, answer)
    if answer.is_yes or stored.revision >= MAXIMUM_REVISIONS:
        sent = _deliver(session, stored.draft, answers)
        remove_draft(session.root, stored.draft_uuid)
        return sent
    save_draft(session.root, StoredDraft(stored.draft_uuid, stored.draft, stored.revision, answers, AWAITING_REVISION))
    return ReviseFirst(stored.draft_uuid, stored.revision, MAXIMUM_REVISIONS - stored.revision)


def send_message(
    session: SignalSession,
    draft: MessageDraft,
    kinds: Mapping[str, MessageKind],
    pattern_text: str,
    service: FramingService,
    revises: str | None = None,
) -> SendOutcome:
    """Refuse a draft missing its kind's fixed fields; otherwise check its framing and send it, or say what is owed."""
    require_sendable(draft, kinds.get(draft.kind), ENGINE)
    if revises is None:
        stored = StoredDraft(session.mint(), draft, 0, (), AWAITING_REVISION)
    else:
        earlier = load_draft(session.root, revises)
        if earlier.state != AWAITING_REVISION:
            raise InvalidArgument(
                f"the draft {revises} waits on a review agent's answer, not a revision; record it with `engine-signal answer`"
            )
        stored = StoredDraft(earlier.draft_uuid, draft, earlier.revision + 1, earlier.answers, AWAITING_REVISION)
    standard = framing_standard(pattern_text, kinds[draft.kind])
    judged = draft_as_judged(draft)
    outcome = service(framing_request(standard, judged), stored.revision)
    if isinstance(outcome, LeftToReviewAgent):
        owed = StoredDraft(stored.draft_uuid, draft, stored.revision, stored.answers, AWAITING_REVIEW_AGENT)
        save_draft(session.root, owed, review_agent_prompt(standard, judged))
        return OwedToReviewAgent(stored.draft_uuid, prompt_path(session.root, stored.draft_uuid), outcome.reason)
    return _settle(session, stored, outcome)


def record_review_agent_answer(session: SignalSession, draft_uuid: str, is_yes: bool, model: str, seconds: float) -> Sent | ReviseFirst:
    if not model.strip():
        raise InvalidArgument("--model names the model the review agent ran on")
    if seconds < 0:
        raise InvalidArgument("--seconds is how long the review agent took, zero or more")
    stored = load_draft(session.root, draft_uuid)
    if stored.state != AWAITING_REVIEW_AGENT:
        raise InvalidArgument(f"the draft {draft_uuid} waits on a revision, not a review agent's answer; send it again with --revises")
    return _settle(session, stored, FramingAnswer(stored.revision, is_yes, REVIEW_AGENT, model.strip(), seconds))


@dataclass(frozen=True)
class Inbox:
    unread: list[StoredMessage]  # in sequence order, each to act on or defer
    rejected: list[tuple[str, str]]  # (message_uuid, why), each now acknowledged as rejected
    gap_at: int | None  # a missing sequence; nothing after it is listed until it arrives


def _require_steward(session: SignalSession) -> None:
    if not session.has_steward:
        raise InvalidArgument(f"no steward started this session ({QUEUE_VARIABLE} is not set), so no message can arrive")


def _why_unreadable(stored: StoredMessage, session: SignalSession, kinds: Mapping[str, MessageKind]) -> str | int:
    """Why a message to this engine cannot be read, or its holder epoch when it can."""
    try:
        header, body = read_message(stored.text)
    except UnreadableMessage as error:
        return str(error)
    expected: dict[str, object] = {
        "message_uuid": stored.message_uuid,
        "request": session.request,
        "engine": session.engine,
        "direction": TO_ENGINE,
        "sequence": stored.sequence,
    }
    wrong = [name for name, value in expected.items() if header.get(name) != value]
    if wrong:
        return f"its header does not match where it was found: {', '.join(wrong)}"
    kind = kinds.get(str(header.get("kind")))
    if kind is None or not kind.is_sent_by(STEWARD):
        return f"`{header.get('kind')}` is not a kind the steward sends"
    epoch = header.get("holder_epoch")
    if not isinstance(epoch, int) or isinstance(epoch, bool) or epoch < 0:
        return "its holder_epoch is not a whole number"
    if not body:
        return "its body is empty"
    return epoch


def _acknowledgement_text(session: SignalSession, message_uuid: str, outcome: str, note: str) -> str:
    fields: dict[str, Any] = {
        "acknowledgement_uuid": session.mint(),
        "message_uuid": message_uuid,
        "outcome": outcome,
        "note": note,
        "acknowledged_at": session.now(),
    }
    return yaml.dump(fields, Dumper=UTCTimeDumper, sort_keys=False, allow_unicode=True)


def _add_acknowledgement(session: SignalSession, message_uuid: str, outcome: str, note: str) -> None:
    text = _acknowledgement_text(session, message_uuid, outcome, note)
    session.transport.add_acknowledgement(_stream(session, TO_ENGINE), message_uuid, text)


def read_inbox(session: SignalSession, kinds: Mapping[str, MessageKind]) -> Inbox:
    """Unread mail in the stream's order up to any gap. Unreadable mail, and mail from a replaced holder (an older epoch
    than the newest seen), is acknowledged as rejected so the steward sees it and it never becomes the session's to close."""
    _require_steward(session)
    stream = _stream(session, TO_ENGINE)
    messages = session.transport.messages(stream)
    acknowledged = session.transport.acknowledged(stream)
    read = {stored.message_uuid: _why_unreadable(stored, session, kinds) for stored in messages}
    newest = max((epoch for epoch in read.values() if isinstance(epoch, int)), default=0)
    present = {stored.sequence for stored in messages}
    gap_at = next((sequence for sequence in range(1, max(present, default=0) + 1) if sequence not in present), None)
    unread: list[StoredMessage] = []
    rejected: list[tuple[str, str]] = []
    for stored in messages:
        if stored.message_uuid in acknowledged or (gap_at is not None and stored.sequence > gap_at):
            continue
        outcome = read[stored.message_uuid]
        why = outcome if isinstance(outcome, str) else STALE_EPOCH.format(epoch=outcome, newest=newest) if outcome < newest else None
        if why is None:
            unread.append(stored)
            continue
        _add_acknowledgement(session, stored.message_uuid, REJECTED, why)
        rejected.append((stored.message_uuid, why))
    return Inbox(unread, rejected, gap_at)


def acknowledge(session: SignalSession, message_uuid: str, outcome: str, note: str) -> None:
    """Record that a message was acted on, or deferred with a reason; refused for a message already acknowledged."""
    _require_steward(session)
    if not note.strip():
        raise InvalidArgument("say what was done with the message" if outcome == ACTED_ON else "--reason says why the message is deferred")
    if message_uuid not in {stored.message_uuid for stored in session.transport.messages(_stream(session, TO_ENGINE))}:
        raise InvalidArgument(f"no message {message_uuid} has been sent to this engine for this request")
    _add_acknowledgement(session, message_uuid, outcome, note.strip())


def wake_sentence(request: str) -> str:
    """The one sentence a wait prints: identifiers only, never a message's content."""
    return f"Unread messages for request {request}: run `{runnable('engine-signal inbox')}`."


def has_unread(session: SignalSession) -> bool:
    stream = _stream(session, TO_ENGINE)
    acknowledged = session.transport.acknowledged(stream)
    return any(stored.message_uuid not in acknowledged for stored in session.transport.messages(stream))


def wait_for_mail(session: SignalSession, sleep: Callable[[float], None], poll_seconds: float, timeout_seconds: float | None) -> bool:
    """Block until mail is unread; False when the timeout passes first."""
    _require_steward(session)
    waited = 0.0
    while not has_unread(session):
        if timeout_seconds is not None and waited >= timeout_seconds:
            return False
        sleep(poll_seconds)
        waited += poll_seconds
    return True
