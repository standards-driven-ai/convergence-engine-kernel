"""engine-signal: an engine's messages to and from its steward (`guideline:engine-messages`).

Exit codes: 0 done; 1 the framing check answered no and the message waits on a revision, or a wait timed out;
2 refused (the message or an argument fails the standard); 3 the framing check is owed to a review agent in the session.
"""

import argparse
import datetime
import os
import sys
import time
from collections.abc import Callable, Mapping
from pathlib import Path

from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.identity import mint_time_ordered_uuid
from convergence_engine_kernel.kernel_data import read_kernel_file
from convergence_engine_kernel.messages.compose import MessageDraft
from convergence_engine_kernel.messages.drafts import OUTBOX
from convergence_engine_kernel.messages.framing_service import FramingService, configured_framing_service
from convergence_engine_kernel.messages.kinds import ENGINE_MESSAGE_PATTERN, message_kinds
from convergence_engine_kernel.messages.operations import (
    ACTED_ON,
    DEFERRED,
    OUTBOX_REQUEST,
    ReviseFirst,
    SendOutcome,
    Sent,
    acknowledge,
    read_inbox,
    record_review_agent_answer,
    send_message,
    signal_session,
    wait_for_mail,
    wake_sentence,
)
from convergence_engine_kernel.tool_commands import runnable

EXIT_REVISE = 1
EXIT_REFUSED = 2
EXIT_OWED = 3


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="engine-signal",
        description=(
            "Send a message to the steward, checked against pattern:engine-message before it leaves; list, acknowledge "
            "or defer the steward's messages; wait for mail. The queue is the one the steward set when it started this session."
        ),
    )
    parser.add_argument("--root", default=".", help="the engine checkout's root (default: the current directory)")
    commands = parser.add_subparsers(dest="command", required=True)

    send = commands.add_parser("send", help="send a message of a kind with its fixed fields and a body")
    send.add_argument("kind", help="a kind from registry:message-kinds that an engine sends")
    send.add_argument("--field", action="append", default=[], metavar="NAME=VALUE", help="a fixed field of the kind; repeat for each")
    body = send.add_mutually_exclusive_group(required=True)
    body.add_argument("--body", help="the body: prose and references")
    body.add_argument("--body-file", type=Path, help="a file holding the body")
    send.add_argument("--ask", default=None, help="the ask the message concerns, when it concerns one")
    send.add_argument("--reply-to", default=None, help="the message_uuid this message answers, when it answers one")
    send.add_argument("--revises", default=None, metavar="DRAFT", help="the draft this revises, after the framing check answered no")

    answer = commands.add_parser("answer", help="record a review agent's answer to a draft's framing check")
    answer.add_argument("draft", help="the draft's UUID, as send printed it")
    answer.add_argument("answer", choices=("yes", "no"))
    answer.add_argument("--model", required=True, help="the model the review agent ran on")
    answer.add_argument("--seconds", required=True, type=float, help="how long the review agent took")

    commands.add_parser("inbox", help="print the steward's messages to this engine that have no acknowledgement")

    ack = commands.add_parser("ack", help="acknowledge a message as acted on; it is never acted on again")
    ack.add_argument("message", help="the message_uuid")
    ack.add_argument("--note", required=True, help="what was done with it")

    defer = commands.add_parser("defer", help="acknowledge a message as deferred, with the reason")
    defer.add_argument("message", help="the message_uuid")
    defer.add_argument("--reason", required=True, help="why it is deferred")

    wait = commands.add_parser("wait", help="block until mail arrives, print one sentence naming the request, and exit")
    wait.add_argument("--poll-seconds", type=float, default=1.0, help="how often to look (default: 1)")
    wait.add_argument("--timeout-seconds", type=float, default=None, help="give up after this long (exit 1); default: never")
    return parser


def _fields(pairs: list[str]) -> dict[str, str]:
    fields: dict[str, str] = {}
    for pair in pairs:
        name, separator, value = pair.partition("=")
        if not separator or not name.strip():
            raise InvalidArgument(f"--field `{pair}` is not NAME=VALUE")
        if name.strip() in fields:
            raise InvalidArgument(f"--field {name.strip()} is given twice")
        fields[name.strip()] = value.strip()
    return fields


def _draft(arguments: argparse.Namespace) -> MessageDraft:
    text = arguments.body if arguments.body is not None else arguments.body_file.read_text(encoding="utf-8")
    return MessageDraft(arguments.kind, _fields(arguments.field), text, arguments.ask, arguments.reply_to)


def _report(outcome: SendOutcome) -> int:
    if isinstance(outcome, Sent):
        print(f"sent {outcome.message_uuid} (sequence {outcome.sequence}, framing_check: {outcome.framing_check})")
        if outcome.kept_in_outbox:
            print(
                f"No steward started this session, so the message is kept in {OUTBOX}/{OUTBOX_REQUEST}/ and nothing will "
                "route it: tell the person; what it asks is theirs to carry."
            )
        return 0
    if isinstance(outcome, ReviseFirst):
        print(
            f"The framing check answered no. Revise the message where {ENGINE_MESSAGE_PATTERN} says it falls short, then send "
            f"it again with --revises {outcome.draft_uuid}. {outcome.revisions_left} revision(s) left before it is sent "
            "with framing_check: failed."
        )
        return EXIT_REVISE
    print(
        f"The framing check is owed to a review agent: {outcome.reason}. Run a subagent of this session, on the smallest "
        f"model that answers reliably, with only the prompt in {outcome.prompt}; then record its answer: "
        f"`{runnable(f'engine-signal answer {outcome.draft_uuid} yes|no --model MODEL --seconds SECONDS')}`."
    )
    return EXIT_OWED


def main(
    argv: list[str] | None = None,
    environment: Mapping[str, str] | None = None,
    framing_service: Callable[[Path], FramingService] = configured_framing_service,
    now: Callable[[], datetime.datetime] = lambda: datetime.datetime.now(datetime.UTC),
    mint: Callable[[], str] = mint_time_ordered_uuid,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    arguments = _parser().parse_args(argv)
    root = Path(arguments.root).resolve()
    try:
        if not root.is_dir():
            raise InvalidArgument(f"--root {root} is not a directory")
        session = signal_session(root, os.environ if environment is None else environment, now, mint)
        if arguments.command == "send":
            pattern = read_kernel_file(ENGINE_MESSAGE_PATTERN)
            outcome = send_message(session, _draft(arguments), message_kinds(), pattern, framing_service(root), arguments.revises)
            return _report(outcome)
        if arguments.command == "answer":
            return _report(
                record_review_agent_answer(session, arguments.draft, arguments.answer == "yes", arguments.model, arguments.seconds)
            )
        if arguments.command == "inbox":
            inbox = read_inbox(session, message_kinds())
            for message_uuid, why in inbox.rejected:
                print(f"rejected {message_uuid}: {why}")
            for stored in inbox.unread:
                print(stored.text.rstrip() + "\n")
            if inbox.gap_at is not None:
                print(
                    f"sequence {inbox.gap_at} has not arrived; later messages wait until it does. Tell the steward in a `blocked` message."
                )
            if not inbox.unread:
                print("no unread messages")
            return 0
        if arguments.command in ("ack", "defer"):
            acted = arguments.command == "ack"
            acknowledge(session, arguments.message, ACTED_ON if acted else DEFERRED, arguments.note if acted else arguments.reason)
            return 0
        if not wait_for_mail(session, sleep, arguments.poll_seconds, arguments.timeout_seconds):
            print("no mail arrived before the timeout; arm the wait again")
            return EXIT_REVISE
        assert session.request is not None  # wait_for_mail refuses a session with no steward
        print(wake_sentence(session.request))
        return 0
    except (KernelError, OSError) as error:
        print(f"engine-signal: {error}", file=sys.stderr)
        return EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main())
