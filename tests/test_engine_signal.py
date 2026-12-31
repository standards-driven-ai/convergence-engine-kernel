"""engine-signal: kinds read from their home, composing, the framing check and its two-revision limit, the transport,
receiving, waiting, and the command line, including send, inbox, ack and wait across two processes."""

import datetime
import os
import subprocess
import sys
import threading
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml

from convergence_engine_kernel.errors import InvalidArgument, MalformedDocument
from convergence_engine_kernel.kernel_data import read_kernel_file
from convergence_engine_kernel.messages import cli
from convergence_engine_kernel.messages.compose import (
    FAILED,
    PASSED,
    TO_ENGINE,
    TO_STEWARD,
    EngineMessageHeader,
    FramingAnswer,
    MessageDraft,
    UnreadableMessage,
    draft_as_judged,
    draft_refusals,
    engine_message_text,
    read_message,
)
from convergence_engine_kernel.messages.drafts import AWAITING_REVIEW_AGENT, AWAITING_REVISION, DRAFTS, OUTBOX, load_draft
from convergence_engine_kernel.messages.framing_check import (
    MAXIMUM_REVISIONS,
    QUESTION_KEY,
    REVIEW_AGENT,
    SERVICE,
    framing_question,
    framing_request,
    framing_standard,
    review_agent_prompt,
    service_verdict,
)
from convergence_engine_kernel.messages.framing_service import (
    WITHHELD,
    FramingService,
    LeftToReviewAgent,
    configured_framing_service,
    service_asking,
)
from convergence_engine_kernel.messages.kinds import (
    ENGINE_MESSAGE_PATTERN,
    MessageKind,
    fixed_fields_of_kinds,
    message_kinds,
    message_kinds_from,
    senders_of_kinds,
)
from convergence_engine_kernel.messages.operations import (
    ACTED_ON,
    DEFERRED,
    OUTBOX_REQUEST,
    QUEUE_VARIABLE,
    REJECTED,
    REQUEST_VARIABLE,
    OwedToReviewAgent,
    ReviseFirst,
    Sent,
    SignalSession,
    acknowledge,
    read_inbox,
    record_review_agent_answer,
    send_message,
    signal_session,
    wait_for_mail,
    wake_sentence,
)
from convergence_engine_kernel.messages.transport import (
    AlreadyAcknowledged,
    DirectoryQueue,
    StoredMessage,
    StreamAddress,
    require_address,
    transport_at,
)
from convergence_engine_kernel.review.hybrid.closed_questions import (
    ClosedQuestionError,
    ClosedQuestionRequest,
    ClosedQuestionResult,
    RetryPolicy,
    YesNoAnswer,
)
from tests.conftest import fixed_uuid

REQUEST = "0190b8a0-0000-7000-8000-000000000001"
ENGINE_SLUG = "software-design"
NOW = datetime.datetime(2026, 12, 8, 9, 30, tzinfo=datetime.UTC)
PATTERN = read_kernel_file(ENGINE_MESSAGE_PATTERN)
KINDS = message_kinds()


def a_need(**changes: str) -> MessageDraft:
    fields = {
        "result_kind": "a rendered logo in SVG",
        "purpose": "ask 2 needs a mark for the page header; this engine places it",
        "example_of_done": "a 48 by 48 SVG with the group's colours on branch design/logo",
        "follows_ask": "ask-2",
        "blocking": "no",
    } | changes
    return MessageDraft("need", fields, "The header layout is ready except for the mark; see commit abc1234.")


def time_ordered_minter() -> Callable[[], str]:
    counter: Iterator[int] = iter(range(1, 10_000))
    return lambda: f"0190b8a0-0000-7000-8000-{next(counter):012d}"


@pytest.fixture
def engine_root(tmp_path: Path) -> Path:
    (tmp_path / "engine.yaml").write_text(f"engine_slug: {ENGINE_SLUG}\n", encoding="utf-8")
    return tmp_path


@pytest.fixture
def queue(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("queue")


def steward_session(engine_root: Path, queue: Path) -> SignalSession:
    environment = {QUEUE_VARIABLE: queue.as_uri(), REQUEST_VARIABLE: REQUEST}
    return signal_session(engine_root, environment, lambda: NOW, time_ordered_minter())


def answering(*answers: bool | None) -> tuple[FramingService, list[int]]:
    """A service that answers in turn (None: leaves it to a review agent), and the revisions it was asked about."""
    asked: list[int] = []
    remaining = list(answers)

    def ask(_request: ClosedQuestionRequest, revision: int) -> FramingAnswer | LeftToReviewAgent:
        asked.append(revision)
        verdict = remaining.pop(0)
        if verdict is None:
            return LeftToReviewAgent("no service in this test")
        return FramingAnswer(revision, verdict, SERVICE, "closed-question-model", 0.4)

    return ask, asked


def sent_headers(queue: Path) -> list[dict[str, Any]]:
    directory = queue / REQUEST / ENGINE_SLUG / TO_STEWARD / "messages"
    return [read_message(path.read_text(encoding="utf-8"))[0] for path in sorted(directory.iterdir())]


def steward_writes(queue: Path, message_uuid: str, **header: object) -> None:
    fields: dict[str, object] = {
        "message_uuid": message_uuid,
        "request": REQUEST,
        "engine": ENGINE_SLUG,
        "direction": TO_ENGINE,
        "kind": "answer",
        "holder_epoch": 1,
        "authentication": "",
    } | header
    directory = queue / REQUEST / ENGINE_SLUG / TO_ENGINE / "messages"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{message_uuid}.md").write_text(f"---\n{yaml.safe_dump(fields)}---\n\nUse the blue mark.\n", encoding="utf-8")


def steward_uuid(number: int) -> str:
    return f"0190b8a0-0000-7000-9000-{number:012d}"


# The kinds, read from the registry and the guideline


def test_the_kinds_and_their_fixed_fields_are_read_from_their_homes() -> None:
    need = KINDS["need"]
    assert need.senders == frozenset({"engine"})
    assert [field.name for field in need.fixed_fields] == ["result_kind", "purpose", "example_of_done", "follows_ask", "blocking"]
    assert next(field for field in need.fixed_fields if field.name == "blocking").values == ("yes", "no")
    assert KINDS["cancel"].senders == frozenset({"steward"})
    assert KINDS["question"].senders == frozenset({"engine", "steward"})
    assert KINDS["cancel"].fixed_fields == ()
    options = next(field for field in KINDS["question"].fixed_fields if field.name == "options")
    assert not options.always_given
    assert next(field for field in KINDS["ready"].fixed_fields if field.name == "ask").is_header_field


def test_a_registry_row_without_a_sender_is_refused() -> None:
    with pytest.raises(MalformedDocument, match="sender"):
        senders_of_kinds("| `need` | nobody | soon | no | x |\n")
    with pytest.raises(MalformedDocument, match="senders"):
        senders_of_kinds("| `need` | engine, nobody | soon | no | x |\n")
    with pytest.raises(MalformedDocument, match="senders"):
        senders_of_kinds("| `need` | engine, engine | soon | no | x |\n")
    with pytest.raises(MalformedDocument, match="no kinds"):
        senders_of_kinds("no table\n")


def test_a_kind_may_name_both_senders() -> None:
    senders = senders_of_kinds("| `question` | engine, steward | at-once | yes | x |\n| `need` | engine | soon | no | x |\n")
    assert senders == {"question": frozenset({"engine", "steward"}), "need": frozenset({"engine"})}
    assert KINDS["question"].is_sent_by("engine") and KINDS["question"].is_sent_by("steward")
    assert not KINDS["need"].is_sent_by("steward")


def test_a_pattern_without_its_fixed_fields_section_or_with_a_short_row_is_refused() -> None:
    with pytest.raises(MalformedDocument, match="Fixed Fields by Kind"):
        fixed_fields_of_kinds("# Title\n\n## Other\n")
    with pytest.raises(MalformedDocument, match="is not kind, field"):
        fixed_fields_of_kinds("### Fixed Fields by Kind\n\n| `need` | `purpose` | always |\n")


def test_fixed_fields_for_a_kind_the_registry_does_not_list_are_refused() -> None:
    registry = "---\nx: 1\n---\n| `need` | engine | soon | no | x |\n"
    pattern = "---\nx: 1\n---\n### Fixed Fields by Kind\n\n| `wish` | `what` | always | any | x |\n"
    with pytest.raises(MalformedDocument, match="wish"):
        message_kinds_from(registry, pattern)


# Composing


def test_a_complete_need_has_no_refusals() -> None:
    assert draft_refusals(a_need(), KINDS["need"], "engine") == []


def test_an_unknown_kind_and_a_steward_kind_are_refused() -> None:
    assert draft_refusals(MessageDraft("wish", {}, "x"), None, "engine") == ["`wish` is not a kind in registry:message-kinds"]
    assert draft_refusals(MessageDraft("cancel", {}, "x"), KINDS["cancel"], "engine") == [
        "a `cancel` is sent by the steward, not by the engine"
    ]


def test_a_kind_both_parties_send_is_not_refused_for_its_sender() -> None:
    question = MessageDraft("question", {"question": "Which colour?", "for": "member", "meanwhile": "waits"}, "x")
    assert draft_refusals(question, KINDS["question"], "engine") == []


def test_every_missing_fixed_field_is_named() -> None:
    draft = MessageDraft("need", {"purpose": "x", "blocking": "no"}, "body")
    refusals = draft_refusals(draft, KINDS["need"], "engine")
    assert refusals == [
        "the fixed field `result_kind` is missing",
        "the fixed field `example_of_done` is missing",
        "the fixed field `follows_ask` is missing",
    ]


def test_a_blank_field_an_unknown_field_and_an_empty_body_are_refused() -> None:
    draft = MessageDraft("need", {**a_need().fields, "purpose": "  ", "route_to": "the visual engine"}, " ")
    assert draft_refusals(draft, KINDS["need"], "engine") == [
        "the fixed field `purpose` is missing",
        "`route_to` is not a fixed field of `need`",
        "the body is empty",
    ]


def test_a_value_outside_a_fields_values_is_refused() -> None:
    assert draft_refusals(a_need(blocking="maybe"), KINDS["need"], "engine") == ["`blocking` is one of yes, no, not `maybe`"]


def test_a_header_field_is_given_in_the_header_not_as_a_field() -> None:
    fields = {"where": "branch design/x", "done_against": "matches the example", "checks": "lint, tests"}
    without_ask = MessageDraft("ready", fields, "Ready.")
    assert draft_refusals(without_ask, KINDS["ready"], "engine") == ["the fixed field `ask` is missing"]
    as_a_field = MessageDraft("ready", {**fields, "ask": "ask-1"}, "Ready.")
    assert "`ask` is not a fixed field of `ready`" in draft_refusals(as_a_field, KINDS["ready"], "engine")
    assert draft_refusals(MessageDraft("ready", fields, "Ready.", ask="ask-1"), KINDS["ready"], "engine") == []


def test_an_optional_field_may_be_left_out() -> None:
    draft = MessageDraft("question", {"question": "Which colour?", "for": "member", "meanwhile": "work on layout"}, "Asked.")
    assert draft_refusals(draft, KINDS["question"], "engine") == []


def test_identifiers_that_are_not_identifiers_are_refused() -> None:
    draft = MessageDraft("need", a_need().fields, "body", ask="../escape", reply_to="not-a-uuid")
    assert draft_refusals(draft, KINDS["need"], "engine") == [
        "the ask `../escape` is not an identifier (a UUID or a slug)",
        "reply_to `not-a-uuid` is not a message's UUID",
    ]


def test_the_message_file_carries_the_header_in_utc_and_the_body() -> None:
    answers = (FramingAnswer(0, False, SERVICE, "m", 0.5), FramingAnswer(1, True, REVIEW_AGENT, "small", 3.0))
    header = EngineMessageHeader(steward_uuid(1), REQUEST, ENGINE_SLUG, NOW, answers)
    text = engine_message_text(a_need(), header)
    parsed, body = read_message(text)
    assert "sent_at: 2026-12-08T09:30:00Z" in text
    assert parsed["direction"] == TO_STEWARD
    assert "sequence" not in parsed
    assert parsed["framing_check"] == PASSED
    assert parsed["authentication"] == ""
    assert parsed["fields"] == dict(a_need().fields)
    assert [answer["answered_by"] for answer in parsed["framing_check_answers"]] == [SERVICE, REVIEW_AGENT]
    assert "ask" not in parsed and "reply_to" not in parsed
    assert body == a_need().body


def test_a_message_whose_last_answer_is_no_is_marked_failed() -> None:
    header = EngineMessageHeader(steward_uuid(1), REQUEST, ENGINE_SLUG, NOW, (FramingAnswer(2, False, SERVICE, "m", 0.5),))
    assert header.framing_check == FAILED


def test_a_file_without_a_readable_header_is_unreadable() -> None:
    with pytest.raises(UnreadableMessage, match="no header"):
        read_message("just text\n")
    with pytest.raises(UnreadableMessage, match="does not parse"):
        read_message("---\n: [\n---\nbody\n")


# The framing check


def test_the_question_is_the_patterns_and_the_material_is_the_kinds() -> None:
    standard = framing_standard(PATTERN, KINDS["need"])
    assert standard.question.startswith("Does this message give every fixed field of its kind")
    assert standard.question.endswith("Answer yes or no.")
    assert "`example_of_done`" in standard.material
    assert "`waiting_on`" not in standard.material  # another kind's field
    assert "## What Does Not Belong" in standard.material and "## The Body" in standard.material


def test_a_pattern_without_its_question_is_refused() -> None:
    with pytest.raises(MalformedDocument, match="quotes no closed question"):
        framing_question("## Conformance Question\n\nNo quote here.\n")


def test_the_service_and_the_review_agent_see_the_same_question_and_message() -> None:
    standard = framing_standard(PATTERN, KINDS["need"])
    judged = draft_as_judged(a_need())
    request = framing_request(standard, judged)
    assert request.questions[QUESTION_KEY].instructions == standard.question
    assert request.state == {"standard": standard.material, "message": judged}
    prompt = review_agent_prompt(standard, judged)
    assert standard.question in prompt and judged in prompt and standard.material in prompt


@pytest.mark.parametrize(("probability", "verdict"), [(0.95, True), (0.8, True), (0.1, False), (0.2, False), (0.5, None), (0.79, None)])
def test_the_service_settles_only_when_confident(probability: float, verdict: bool | None) -> None:
    assert service_verdict(YesNoAnswer(probability), 0.8) is verdict


class FakeClient:
    model = "closed-question-model"

    def __init__(self, outcome: float | ClosedQuestionError) -> None:
        self.outcome = outcome
        self.calls = 0

    def answer(self, request: ClosedQuestionRequest) -> ClosedQuestionResult:
        self.calls += 1
        if isinstance(self.outcome, ClosedQuestionError):
            raise self.outcome
        return ClosedQuestionResult(self.model, {QUESTION_KEY: YesNoAnswer(self.outcome)}, 100, 1, 0.3, False)


def a_request() -> ClosedQuestionRequest:
    return framing_request(framing_standard(PATTERN, KINDS["need"]), draft_as_judged(a_need()))


def no_retry() -> RetryPolicy:
    return RetryPolicy(attempts=1, sleep=lambda _seconds: None)


def test_the_service_answers_yes_and_no_with_its_model_and_time() -> None:
    assert service_asking(FakeClient(0.97), 0.8, (), no_retry())(a_request(), 1) == FramingAnswer(
        1, True, SERVICE, "closed-question-model", 0.3
    )
    assert service_asking(FakeClient(0.02), 0.8, (), no_retry())(a_request(), 0) == FramingAnswer(
        0, False, SERVICE, "closed-question-model", 0.3
    )


def test_an_unconfident_or_failed_service_leaves_the_check_to_a_review_agent() -> None:
    unsure = service_asking(FakeClient(0.5), 0.8, (), no_retry())(a_request(), 0)
    assert isinstance(unsure, LeftToReviewAgent) and "not confident" in unsure.reason
    failed = service_asking(FakeClient(ClosedQuestionError("overloaded")), 0.8, (), no_retry())(a_request(), 0)
    assert isinstance(failed, LeftToReviewAgent) and "overloaded" in failed.reason


def test_a_message_carrying_a_personal_detail_is_never_sent_to_the_service() -> None:
    client = FakeClient(0.97)
    outcome = service_asking(client, 0.8, ("Group's Colours",), no_retry())(a_request(), 0)
    assert outcome == LeftToReviewAgent(WITHHELD)
    assert client.calls == 0


def test_an_engine_with_no_service_configured_leaves_the_check_to_a_review_agent(engine_root: Path) -> None:
    outcome = configured_framing_service(engine_root)(a_request(), 0)
    assert isinstance(outcome, LeftToReviewAgent)


# The transport


def stream(direction: str = TO_STEWARD) -> StreamAddress:
    return StreamAddress(REQUEST, ENGINE_SLUG, direction)


def messages_directory(queue: Path, direction: str = TO_STEWARD) -> Path:
    return queue / REQUEST / ENGINE_SLUG / direction / "messages"


def acknowledgements_directory(queue: Path, direction: str = TO_ENGINE) -> Path:
    return queue / REQUEST / ENGINE_SLUG / direction / "acknowledgements"


def acknowledgement_of(queue: Path, message_uuid: str) -> dict[str, Any]:
    [written] = acknowledgements_directory(queue).glob(f"{message_uuid}-*.yaml")
    loaded: dict[str, Any] = yaml.safe_load(written.read_text())
    return loaded


def merged(*hosts: Path, into: Path) -> Path:
    """The queues two hosts wrote, each on its own branch, merged: refused, as git would conflict, if a path is written twice."""
    for host in hosts:
        for written in sorted(path for path in host.rglob("*") if path.is_file()):
            target = into / written.relative_to(host)
            assert not target.exists(), f"{target.relative_to(into)} is written by two hosts"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(written.read_bytes())
    return into


def test_a_message_is_named_by_its_uuid_and_the_path_returned_is_the_file_written(queue: Path) -> None:
    transport = DirectoryQueue(queue)
    path = transport.append_message(stream(), steward_uuid(1), "message 1\n")
    assert path == messages_directory(queue) / f"{steward_uuid(1)}.md"
    assert path.read_text(encoding="utf-8") == "message 1\n"
    assert transport.messages(stream()) == [StoredMessage(steward_uuid(1), "message 1\n")]


def test_messages_are_in_the_order_of_their_uuids_whatever_order_they_arrive_in(queue: Path) -> None:
    transport = DirectoryQueue(queue)
    for number in (3, 1, 2):
        transport.append_message(stream(), steward_uuid(number), f"message {number}\n")
    assert [stored.text for stored in transport.messages(stream())] == ["message 1\n", "message 2\n", "message 3\n"]


def test_two_hosts_writing_one_stream_never_write_the_same_path_and_merge_in_order(tmp_path: Path) -> None:
    first, second = DirectoryQueue(tmp_path / "first-host"), DirectoryQueue(tmp_path / "second-host")
    for number in range(1, 7):  # minted in time order, alternating between the hosts
        (first if number % 2 else second).append_message(stream(), steward_uuid(number), f"message {number}\n")
    first.add_acknowledgement(stream(), steward_uuid(1), steward_uuid(101), "outcome: acted-on\n")
    second.add_acknowledgement(stream(), steward_uuid(2), steward_uuid(102), "outcome: deferred\n")
    queue = DirectoryQueue(merged(first.root, second.root, into=tmp_path / "merged"))
    assert [stored.message_uuid for stored in queue.messages(stream())] == [steward_uuid(number) for number in range(1, 7)]
    assert queue.acknowledged(stream()) == frozenset({steward_uuid(1), steward_uuid(2)})


def test_two_hosts_acknowledging_one_message_merge_and_it_counts_once(tmp_path: Path) -> None:
    first, second = DirectoryQueue(tmp_path / "first-host"), DirectoryQueue(tmp_path / "second-host")
    first.add_acknowledgement(stream(TO_ENGINE), steward_uuid(1), steward_uuid(101), "outcome: acted-on\n")
    second.add_acknowledgement(stream(TO_ENGINE), steward_uuid(1), steward_uuid(102), "outcome: acted-on\n")
    queue = DirectoryQueue(merged(first.root, second.root, into=tmp_path / "merged"))
    assert queue.acknowledged(stream(TO_ENGINE)) == frozenset({steward_uuid(1)})


def test_concurrent_senders_on_one_host_each_keep_their_message(queue: Path) -> None:
    transport = DirectoryQueue(queue)

    def send_ten(writer: int) -> None:
        for number in range(10):
            transport.append_message(stream(), steward_uuid(writer * 100 + number), f"{writer * 100 + number}\n")

    threads = [threading.Thread(target=send_ten, args=(writer,)) for writer in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    stored = transport.messages(stream())
    expected = sorted(writer * 100 + number for writer in range(8) for number in range(10))
    assert [message.message_uuid for message in stored] == [steward_uuid(number) for number in expected]
    assert all(message.text == f"{int(message.message_uuid[-12:])}\n" for message in stored)


def test_a_message_uuid_already_in_the_stream_is_refused_and_the_first_kept(queue: Path) -> None:
    transport = DirectoryQueue(queue)
    transport.append_message(stream(), steward_uuid(1), "first\n")
    with pytest.raises(InvalidArgument, match="already holds a message"):
        transport.append_message(stream(), steward_uuid(1), "second\n")
    assert transport.messages(stream()) == [StoredMessage(steward_uuid(1), "first\n")]


@pytest.mark.parametrize("identifier", [fixed_uuid(1, 4), "01", f"{steward_uuid(1)}/x"])
def test_a_queue_file_is_named_only_by_a_time_ordered_uuid(queue: Path, identifier: str) -> None:
    transport = DirectoryQueue(queue)
    with pytest.raises(InvalidArgument, match="time-ordered"):
        transport.append_message(stream(), identifier, "text\n")
    with pytest.raises(InvalidArgument, match="time-ordered"):
        transport.add_acknowledgement(stream(), steward_uuid(1), identifier, "outcome: acted-on\n")
    with pytest.raises(InvalidArgument, match="time-ordered"):
        transport.add_acknowledgement(stream(), identifier, steward_uuid(2), "outcome: acted-on\n")
    assert not (queue / REQUEST).exists()


def test_an_acknowledgement_is_named_by_its_own_uuid_and_added_once(queue: Path) -> None:
    transport = DirectoryQueue(queue)
    path = transport.add_acknowledgement(stream(TO_ENGINE), steward_uuid(1), steward_uuid(101), "outcome: acted-on\n")
    assert path == acknowledgements_directory(queue) / f"{steward_uuid(1)}-{steward_uuid(101)}.yaml"
    assert path.read_text(encoding="utf-8") == "outcome: acted-on\n"
    assert transport.acknowledged(stream(TO_ENGINE)) == frozenset({steward_uuid(1)})
    with pytest.raises(AlreadyAcknowledged):
        transport.add_acknowledgement(stream(TO_ENGINE), steward_uuid(1), steward_uuid(102), "outcome: acted-on\n")
    assert [written.name for written in acknowledgements_directory(queue).iterdir()] == [path.name]


@pytest.mark.parametrize(
    ("directory", "name", "read"),
    [
        ("messages", f"000001-{steward_uuid(1)}.md", DirectoryQueue.messages),
        ("acknowledgements", f"{steward_uuid(1)}.yaml", DirectoryQueue.acknowledged),
    ],
)
def test_a_file_in_the_earlier_layout_is_refused_not_skipped(
    queue: Path, directory: str, name: str, read: Callable[[DirectoryQueue, StreamAddress], object]
) -> None:
    written = queue / REQUEST / ENGINE_SLUG / TO_STEWARD / directory / name
    written.parent.mkdir(parents=True)
    written.write_text("outcome: acted-on\n")
    with pytest.raises(MalformedDocument, match="earlier layout"):
        read(DirectoryQueue(queue), stream())


def test_an_empty_stream_has_no_messages_and_no_acknowledgements(queue: Path) -> None:
    assert DirectoryQueue(queue).messages(stream()) == []
    assert DirectoryQueue(queue).acknowledged(stream()) == frozenset()


@pytest.mark.parametrize(
    "address",
    [
        StreamAddress("../up", ENGINE_SLUG, TO_STEWARD),
        StreamAddress(REQUEST, "a/b", TO_STEWARD),
        StreamAddress(REQUEST, ENGINE_SLUG, "sideways"),
    ],
)
def test_an_address_that_is_not_identifiers_and_a_direction_is_refused(address: StreamAddress) -> None:
    with pytest.raises(InvalidArgument):
        require_address(address)


def test_only_a_file_url_names_a_transport(queue: Path) -> None:
    assert transport_at(queue.as_uri()) == DirectoryQueue(queue)
    for address in ("https://relay.example/queue", "file:relative/path", str(queue), "file://otherhost/queue"):
        with pytest.raises(InvalidArgument, match="file: URL"):
            transport_at(address)


# Where the queue is


def test_with_no_steward_the_session_keeps_its_messages_in_the_outbox(engine_root: Path) -> None:
    session = signal_session(engine_root, {}, lambda: NOW, time_ordered_minter())
    assert session.request is None
    assert session.transport == DirectoryQueue(engine_root / OUTBOX)


def test_a_steward_sets_both_variables_or_neither(engine_root: Path, queue: Path) -> None:
    with pytest.raises(InvalidArgument, match="both"):
        signal_session(engine_root, {QUEUE_VARIABLE: queue.as_uri()}, lambda: NOW, time_ordered_minter())
    with pytest.raises(InvalidArgument, match="not a request"):
        signal_session(engine_root, {QUEUE_VARIABLE: queue.as_uri(), REQUEST_VARIABLE: "../x"}, lambda: NOW, time_ordered_minter())


def test_outside_an_engine_checkout_the_tool_refuses(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgument, match="engine_slug"):
        signal_session(tmp_path, {}, lambda: NOW, time_ordered_minter())


# Sending: the check and the two-revision limit


def test_a_message_that_passes_is_sent_once_and_its_draft_removed(engine_root: Path, queue: Path) -> None:
    service, asked = answering(True)
    outcome = send_message(steward_session(engine_root, queue), a_need(), KINDS, PATTERN, service)
    assert isinstance(outcome, Sent) and outcome.framing_check == PASSED and not outcome.kept_in_outbox
    assert asked == [0]
    [header] = sent_headers(queue)
    assert header["framing_check"] == PASSED and header["request"] == REQUEST and header["engine"] == ENGINE_SLUG
    assert header["framing_check_answers"] == [
        {"revision": 0, "answer": "yes", "answered_by": SERVICE, "model": "closed-question-model", "seconds": 0.4}
    ]
    assert not any((engine_root / DRAFTS).glob("*.yaml"))


def test_a_message_missing_a_fixed_field_is_refused_before_the_check_and_nothing_is_written(engine_root: Path, queue: Path) -> None:
    service, asked = answering()
    draft = MessageDraft("need", {"purpose": "x"}, "body")
    with pytest.raises(InvalidArgument, match="result_kind"):
        send_message(steward_session(engine_root, queue), draft, KINDS, PATTERN, service)
    assert asked == []
    assert not (queue / REQUEST).exists()
    assert not (engine_root / DRAFTS).exists()


def test_a_no_asks_for_a_revision_and_a_passing_revision_is_sent(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    service, asked = answering(False, True)
    first = send_message(session, a_need(example_of_done="something good"), KINDS, PATTERN, service)
    assert isinstance(first, ReviseFirst) and first.revision == 0 and first.revisions_left == MAXIMUM_REVISIONS
    assert load_draft(engine_root, first.draft_uuid).state == AWAITING_REVISION
    assert not (queue / REQUEST).exists()
    second = send_message(session, a_need(), KINDS, PATTERN, service, revises=first.draft_uuid)
    assert isinstance(second, Sent) and second.framing_check == PASSED
    assert asked == [0, 1]
    [header] = sent_headers(queue)
    assert [answer["answer"] for answer in header["framing_check_answers"]] == ["no", "yes"]
    assert header["fields"]["example_of_done"] == a_need().fields["example_of_done"]  # the revision is what is sent


def test_after_two_revisions_that_still_fail_the_message_is_sent_marked_failed(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    service, asked = answering(False, False, False)
    first = send_message(session, a_need(), KINDS, PATTERN, service)
    assert isinstance(first, ReviseFirst)
    second = send_message(session, a_need(purpose="revised once"), KINDS, PATTERN, service, revises=first.draft_uuid)
    assert isinstance(second, ReviseFirst) and second.revision == 1 and second.revisions_left == 1
    third = send_message(session, a_need(purpose="revised twice"), KINDS, PATTERN, service, revises=first.draft_uuid)
    assert isinstance(third, Sent) and third.framing_check == FAILED
    assert asked == [0, 1, 2]
    [header] = sent_headers(queue)
    assert header["framing_check"] == FAILED
    assert [answer["revision"] for answer in header["framing_check_answers"]] == [0, 1, 2]
    assert not any((engine_root / DRAFTS).glob("*.yaml"))


def test_revising_a_draft_that_does_not_exist_or_waits_on_a_review_agent_is_refused(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    with pytest.raises(InvalidArgument, match="no draft"):
        send_message(session, a_need(), KINDS, PATTERN, answering(True)[0], revises=steward_uuid(9))
    owed = send_message(session, a_need(), KINDS, PATTERN, answering(None)[0])
    assert isinstance(owed, OwedToReviewAgent)
    with pytest.raises(InvalidArgument, match="review agent's answer"):
        send_message(session, a_need(), KINDS, PATTERN, answering(True)[0], revises=owed.draft_uuid)


def test_a_check_the_service_cannot_answer_is_owed_to_a_review_agent_with_its_prompt(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    owed = send_message(session, a_need(), KINDS, PATTERN, answering(None)[0])
    assert isinstance(owed, OwedToReviewAgent) and owed.reason == "no service in this test"
    assert load_draft(engine_root, owed.draft_uuid).state == AWAITING_REVIEW_AGENT
    prompt = owed.prompt.read_text(encoding="utf-8")
    assert "Answer yes or no." in prompt and a_need().fields["example_of_done"] in prompt
    assert not (queue / REQUEST).exists()
    sent = record_review_agent_answer(session, owed.draft_uuid, True, "small-model", 4.2)
    assert isinstance(sent, Sent) and sent.framing_check == PASSED
    [header] = sent_headers(queue)
    assert header["framing_check_answers"] == [
        {"revision": 0, "answer": "yes", "answered_by": REVIEW_AGENT, "model": "small-model", "seconds": 4.2}
    ]
    assert not owed.prompt.exists()


def test_a_review_agents_no_counts_toward_the_limit_like_the_services(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    owed = send_message(session, a_need(), KINDS, PATTERN, answering(None)[0])
    assert isinstance(owed, OwedToReviewAgent)
    revise = record_review_agent_answer(session, owed.draft_uuid, False, "small-model", 2.0)
    assert isinstance(revise, ReviseFirst) and revise.revisions_left == 2
    with pytest.raises(InvalidArgument, match="waits on a revision"):
        record_review_agent_answer(session, owed.draft_uuid, True, "small-model", 2.0)


@pytest.mark.parametrize(("model", "seconds", "message"), [(" ", 1.0, "--model"), ("small-model", -1.0, "--seconds")])
def test_a_review_agents_answer_names_its_model_and_time(engine_root: Path, queue: Path, model: str, seconds: float, message: str) -> None:
    session = steward_session(engine_root, queue)
    owed = send_message(session, a_need(), KINDS, PATTERN, answering(None)[0])
    assert isinstance(owed, OwedToReviewAgent)
    with pytest.raises(InvalidArgument, match=message):
        record_review_agent_answer(session, owed.draft_uuid, True, model, seconds)


def test_with_no_steward_a_checked_message_is_kept_in_the_outbox(engine_root: Path) -> None:
    session = signal_session(engine_root, {}, lambda: NOW, time_ordered_minter())
    sent = send_message(session, a_need(), KINDS, PATTERN, answering(True)[0])
    assert isinstance(sent, Sent) and sent.kept_in_outbox
    [path] = (engine_root / OUTBOX / OUTBOX_REQUEST / ENGINE_SLUG / TO_STEWARD / "messages").iterdir()
    header, _ = read_message(path.read_text(encoding="utf-8"))
    assert "request" not in header and header["framing_check"] == PASSED


# Receiving


def test_the_inbox_takes_a_question_from_the_steward(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    steward_writes(queue, steward_uuid(1), kind="question")
    inbox = read_inbox(session, KINDS)
    assert [stored.message_uuid for stored in inbox.unread] == [steward_uuid(1)] and inbox.rejected == []


def test_the_inbox_lists_unread_mail_in_order_and_an_acknowledged_message_is_not_offered_again(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    steward_writes(queue, steward_uuid(1))
    steward_writes(queue, steward_uuid(2), kind="cancel")
    assert [stored.message_uuid for stored in read_inbox(session, KINDS).unread] == [steward_uuid(1), steward_uuid(2)]
    acknowledge(session, steward_uuid(1), ACTED_ON, "used the blue mark")
    acknowledge(session, steward_uuid(2), DEFERRED, "finishing the current commit first")
    inbox = read_inbox(session, KINDS)
    assert inbox.unread == [] and inbox.rejected == []
    with pytest.raises(AlreadyAcknowledged):
        acknowledge(session, steward_uuid(1), ACTED_ON, "again")
    acknowledgement = acknowledgement_of(queue, steward_uuid(2))
    assert acknowledgement["outcome"] == DEFERRED and acknowledgement["note"] == "finishing the current commit first"


def test_acknowledging_needs_a_note_and_a_message_that_exists(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    steward_writes(queue, steward_uuid(1))
    with pytest.raises(InvalidArgument, match="--reason"):
        acknowledge(session, steward_uuid(1), DEFERRED, " ")
    with pytest.raises(InvalidArgument, match="no message"):
        acknowledge(session, steward_uuid(7), ACTED_ON, "done")


def test_unreadable_mail_is_rejected_where_the_steward_sees_it(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    steward_writes(queue, steward_uuid(1), kind="need")  # an engine's kind
    steward_writes(queue, steward_uuid(2), engine="another-engine")
    steward_writes(queue, steward_uuid(3), holder_epoch="one")
    directory = queue / REQUEST / ENGINE_SLUG / TO_ENGINE / "messages"
    (directory / f"{steward_uuid(4)}.md").write_text("no header\n", encoding="utf-8")
    inbox = read_inbox(session, KINDS)
    assert inbox.unread == []
    reasons = dict(inbox.rejected)
    assert "not a kind the steward sends" in reasons[steward_uuid(1)]
    assert "engine" in reasons[steward_uuid(2)]
    assert "holder_epoch" in reasons[steward_uuid(3)]
    assert "no header" in reasons[steward_uuid(4)]
    for number in (1, 2, 3, 4):
        assert acknowledgement_of(queue, steward_uuid(number))["outcome"] == REJECTED


def test_a_message_from_a_replaced_holder_is_refused(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    steward_writes(queue, steward_uuid(1), holder_epoch=2)
    steward_writes(queue, steward_uuid(2), holder_epoch=1)
    inbox = read_inbox(session, KINDS)
    assert [stored.message_uuid for stored in inbox.unread] == [steward_uuid(1)]
    assert inbox.rejected == [
        (steward_uuid(2), "its holder epoch 1 is older than 2, the newest seen for this request: a replaced steward session sent it")
    ]


def test_a_message_merged_late_is_listed_in_its_place_and_nothing_waits_for_it(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    steward_writes(queue, steward_uuid(1))
    steward_writes(queue, steward_uuid(3))
    assert [stored.message_uuid for stored in read_inbox(session, KINDS).unread] == [steward_uuid(1), steward_uuid(3)]
    steward_writes(queue, steward_uuid(2))
    assert [stored.message_uuid for stored in read_inbox(session, KINDS).unread] == [steward_uuid(number) for number in (1, 2, 3)]


def test_with_no_steward_there_is_no_inbox_and_no_wait(engine_root: Path) -> None:
    session = signal_session(engine_root, {}, lambda: NOW, time_ordered_minter())
    with pytest.raises(InvalidArgument, match="no steward"):
        read_inbox(session, KINDS)
    with pytest.raises(InvalidArgument, match="no steward"):
        wait_for_mail(session, lambda _seconds: None, 1.0, None)


def test_a_wait_returns_when_mail_arrives_and_not_before(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    naps: list[float] = []

    def sleep(seconds: float) -> None:
        naps.append(seconds)
        if len(naps) == 3:
            steward_writes(queue, steward_uuid(1))

    assert wait_for_mail(session, sleep, 0.5, None)
    assert naps == [0.5, 0.5, 0.5]
    assert wait_for_mail(session, lambda _seconds: pytest.fail("mail is already unread"), 0.5, None)


def test_a_wait_gives_up_at_its_timeout(engine_root: Path, queue: Path) -> None:
    naps: list[float] = []
    assert not wait_for_mail(steward_session(engine_root, queue), naps.append, 1.0, 3.0)
    assert naps == [1.0, 1.0, 1.0]


def test_the_wake_sentence_carries_identifiers_only() -> None:
    assert wake_sentence(REQUEST) == f"Unread messages for request {REQUEST}: run `uv run --frozen engine-signal inbox`."


# The command line


def run_cli(engine_root: Path, queue: Path | None, *argv: str, service: FramingService | None = None) -> int:
    environment = {QUEUE_VARIABLE: queue.as_uri(), REQUEST_VARIABLE: REQUEST} if queue else {}
    chosen = service or answering(True)[0]
    return cli.main(
        ["--root", str(engine_root), *argv], environment, lambda _root: chosen, lambda: NOW, time_ordered_minter(), lambda _s: None
    )


NEED_ARGUMENTS = [f"--field={name}={value}" for name, value in a_need().fields.items()] + ["--body", a_need().body]


def test_the_command_line_sends_and_reports_each_outcome(engine_root: Path, queue: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_cli(engine_root, queue, "send", "need", *NEED_ARGUMENTS) == 0
    assert "framing_check: passed" in capsys.readouterr().out
    assert run_cli(engine_root, queue, "send", "need", *NEED_ARGUMENTS, service=answering(False)[0]) == cli.EXIT_REVISE
    assert "--revises" in capsys.readouterr().out
    assert run_cli(engine_root, queue, "send", "need", *NEED_ARGUMENTS, service=answering(None)[0]) == cli.EXIT_OWED
    assert "engine-signal answer" in capsys.readouterr().out
    assert run_cli(engine_root, queue, "send", "need", "--field", "purpose=x", "--body", "b") == cli.EXIT_REFUSED
    assert "result_kind" in capsys.readouterr().err
    assert run_cli(engine_root, queue, "send", "need", "--field", "purpose", "--body", "b") == cli.EXIT_REFUSED
    assert "NAME=VALUE" in capsys.readouterr().err


def test_the_command_line_tells_the_person_when_there_is_no_steward(engine_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_cli(engine_root, None, "send", "need", *NEED_ARGUMENTS) == 0
    assert "theirs to carry" in capsys.readouterr().out


def test_the_command_line_reads_acknowledges_and_waits(engine_root: Path, queue: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_cli(engine_root, queue, "wait", "--timeout-seconds", "0") == cli.EXIT_REVISE
    steward_writes(queue, steward_uuid(1))
    assert run_cli(engine_root, queue, "wait") == 0
    assert capsys.readouterr().out.strip().endswith(wake_sentence(REQUEST))
    assert run_cli(engine_root, queue, "inbox") == 0
    assert "Use the blue mark." in capsys.readouterr().out
    assert run_cli(engine_root, queue, "defer", steward_uuid(1), "--reason", "after this commit") == 0
    assert run_cli(engine_root, queue, "ack", steward_uuid(1), "--note", "done") == cli.EXIT_REFUSED
    assert "already acknowledged" in capsys.readouterr().err
    assert run_cli(engine_root, queue, "inbox") == 0
    assert "no unread messages" in capsys.readouterr().out


# Across two processes


def engine_signal(engine_root: Path, queue: Path, *argv: str) -> subprocess.CompletedProcess[str]:
    environment = {key: value for key, value in os.environ.items() if key not in {"JEV_API_KEY"}}
    environment |= {QUEUE_VARIABLE: queue.as_uri(), REQUEST_VARIABLE: REQUEST}
    command = [sys.executable, "-m", "convergence_engine_kernel.messages.cli", "--root", str(engine_root), *argv]
    return subprocess.run(command, capture_output=True, text=True, env=environment, check=False)


def test_send_answer_inbox_ack_and_wait_across_two_processes(engine_root: Path, queue: Path) -> None:
    owed = engine_signal(engine_root, queue, "send", "need", *NEED_ARGUMENTS)
    assert owed.returncode == cli.EXIT_OWED, owed.stderr  # no service is configured here: a review agent answers
    draft_uuid = next(path.stem for path in (engine_root / DRAFTS).glob("*.yaml"))
    answered = engine_signal(engine_root, queue, "answer", draft_uuid, "yes", "--model", "small-model", "--seconds", "2.5")
    assert answered.returncode == 0, answered.stderr
    [header] = sent_headers(queue)
    assert header["framing_check"] == PASSED and "sequence" not in header

    waiting = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "convergence_engine_kernel.messages.cli",
            "--root",
            str(engine_root),
            "wait",
            "--poll-seconds",
            "0.05",
            "--timeout-seconds",
            "20",
        ],
        stdout=subprocess.PIPE,
        text=True,
        env={**os.environ, QUEUE_VARIABLE: queue.as_uri(), REQUEST_VARIABLE: REQUEST},
    )
    steward_writes(queue, steward_uuid(1), reply_to=str(header["message_uuid"]))
    output, _ = waiting.communicate(timeout=30)
    assert waiting.returncode == 0
    assert output.strip() == wake_sentence(REQUEST)

    inbox = engine_signal(engine_root, queue, "inbox")
    assert steward_uuid(1) in inbox.stdout
    assert engine_signal(engine_root, queue, "ack", steward_uuid(1), "--note", "used it").returncode == 0
    assert "no unread messages" in engine_signal(engine_root, queue, "inbox").stdout


def test_the_kinds_an_engine_sends_all_have_fixed_fields() -> None:
    engine_kinds = [kind for kind in KINDS.values() if kind.is_sent_by("engine")]
    assert {kind.kind for kind in engine_kinds} == {"need", "question", "ready", "blocked", "attention", "ended"}
    assert all(isinstance(kind, MessageKind) and kind.fixed_fields for kind in engine_kinds)


def test_a_draft_that_cannot_be_read_is_refused_and_named(engine_root: Path, queue: Path) -> None:
    session = steward_session(engine_root, queue)
    first = send_message(session, a_need(), KINDS, PATTERN, answering(False)[0])
    assert isinstance(first, ReviseFirst)
    (engine_root / DRAFTS / f"{first.draft_uuid}.yaml").write_text("draft_uuid: x\n", encoding="utf-8")
    with pytest.raises(InvalidArgument, match="cannot be read"):
        send_message(session, a_need(), KINDS, PATTERN, answering(True)[0], revises=first.draft_uuid)
    with pytest.raises(InvalidArgument, match="not a draft's UUID"):
        load_draft(engine_root, "../../etc")
