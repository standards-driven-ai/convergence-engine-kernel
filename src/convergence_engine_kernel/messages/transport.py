"""The transport: where a message queue's streams are kept, behind an interface that names a request, an engine and a
direction and never a path or a host, so a transport that crosses machines can replace this one without changing a caller.

Only this Python module knows the file layout. A queue is a directory; each stream is written by one party and acknowledged by
the other, and nobody moves or edits a file another wrote:

    {queue}/{request}/{engine}/{direction}/messages/{message_uuid}.md                                       by the sender
    {queue}/{request}/{engine}/{direction}/acknowledgements/{message_uuid}-{acknowledgement_uuid}.yaml      by the receiver

Every file is named by a time-ordered UUID minted for it, so no path is written twice: two hosts writing the same stream,
each committing to its own branch, merge without a conflict. A stream's messages are in the order of their UUIDs, the
sender's time order, and nothing counts them. A message or an acknowledgement is written whole beside its name and then put
in place (`atomic_files`), so a reader sees it whole or not at all. A file named in the earlier layout, which numbered a
stream's messages, is refused rather than skipped, so nothing in a queue is silently lost.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import unquote, urlparse

from convergence_engine_kernel.atomic_files import create_atomically, exclusive_lock
from convergence_engine_kernel.errors import InvalidArgument, KernelError, MalformedDocument
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.messages.compose import IDENTIFIER, TO_ENGINE, TO_STEWARD

DIRECTIONS = frozenset({TO_STEWARD, TO_ENGINE})
MESSAGES = "messages"
ACKNOWLEDGEMENTS = "acknowledgements"
_UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
_MESSAGE_NAME = re.compile(rf"^({_UUID})\.md$")
_ACKNOWLEDGEMENT_NAME = re.compile(rf"^({_UUID})-({_UUID})\.yaml$")
_EARLIER_MESSAGE_NAME = re.compile(rf"^\d{{6}}-{_UUID}\.md$")  # by the stream's sequence, then the message's UUID
_EARLIER_ACKNOWLEDGEMENT_NAME = re.compile(rf"^{_UUID}\.yaml$")  # by the message's UUID alone
FILE_SCHEME = "file"


class AlreadyAcknowledged(KernelError):
    """The message already has an acknowledgement: it has been acted on, deferred or rejected once."""


@dataclass(frozen=True)
class StreamAddress:
    request: str
    engine: str
    direction: str


@dataclass(frozen=True)
class StoredMessage:
    message_uuid: str
    text: str


class MessageTransport(Protocol):
    def append_message(self, stream: StreamAddress, message_uuid: str, text: str) -> object:
        """Put the message in place whole, named by its time-ordered UUID; returns where, in the transport's own terms."""
        ...

    def messages(self, stream: StreamAddress) -> list[StoredMessage]:
        """Every message in the stream, in the order of their UUIDs."""
        ...

    def acknowledged(self, stream: StreamAddress) -> frozenset[str]:
        """The identifiers of the stream's messages that have an acknowledgement."""
        ...

    def add_acknowledgement(self, stream: StreamAddress, message_uuid: str, acknowledgement_uuid: str, text: str) -> object:
        """Put the receiver's acknowledgement in place, named by its own time-ordered UUID; raises AlreadyAcknowledged when
        the message has one here. Returns where, in the transport's own terms."""
        ...


def require_address(stream: StreamAddress) -> None:
    for name, value in (("request", stream.request), ("engine", stream.engine)):
        if not IDENTIFIER.match(value):
            raise InvalidArgument(f"the {name} `{value}` is not an identifier (a UUID or a slug)")
    if stream.direction not in DIRECTIONS:
        raise InvalidArgument(f"the direction `{stream.direction}` is not one of {', '.join(sorted(DIRECTIONS))}")


def require_time_ordered(name: str, value: str) -> None:
    if uuid_version(value) != 7:
        raise InvalidArgument(f"the {name} `{value}` is not a time-ordered (version 7) UUID, which a queue file is named by")


def _names(directory: Path, pattern: re.Pattern[str], earlier: re.Pattern[str]) -> list[re.Match[str]]:
    """The files of a stream's directory named in this layout, in name order; refused when one is in the earlier layout."""
    if not directory.is_dir():
        return []
    matches = []
    for path in directory.iterdir():
        if earlier.match(path.name):
            raise MalformedDocument(f"{path} is named in the queue's earlier layout, by sequence; name it by its own UUID")
        if match := pattern.match(path.name):
            matches.append(match)
    return sorted(matches, key=lambda match: match.group(0))


@dataclass(frozen=True)
class DirectoryQueue:
    """A message queue on a file system the sender and the receiver share."""

    root: Path

    def _stream(self, stream: StreamAddress) -> Path:
        require_address(stream)
        return self.root / stream.request / stream.engine / stream.direction

    def append_message(self, stream: StreamAddress, message_uuid: str, text: str) -> Path:
        """Put the message in place whole and return its path; refused when the stream already holds that UUID."""
        require_time_ordered("message_uuid", message_uuid)
        path = self._stream(stream) / MESSAGES / f"{message_uuid}.md"
        try:
            create_atomically(path, text)
        except FileExistsError:
            raise InvalidArgument(f"the stream already holds a message {message_uuid}; each message has its own UUID") from None
        return path

    def messages(self, stream: StreamAddress) -> list[StoredMessage]:
        directory = self._stream(stream) / MESSAGES
        return [
            StoredMessage(match.group(1), (directory / match.group(0)).read_text(encoding="utf-8"))
            for match in _names(directory, _MESSAGE_NAME, _EARLIER_MESSAGE_NAME)
        ]

    def acknowledged(self, stream: StreamAddress) -> frozenset[str]:
        directory = self._stream(stream) / ACKNOWLEDGEMENTS
        return frozenset(match.group(1) for match in _names(directory, _ACKNOWLEDGEMENT_NAME, _EARLIER_ACKNOWLEDGEMENT_NAME))

    def add_acknowledgement(self, stream: StreamAddress, message_uuid: str, acknowledgement_uuid: str, text: str) -> Path:
        """Put the acknowledgement in place whole and return its path. Under the stream's lock, so two receivers on this
        machine never both acknowledge one message; receivers on two hosts may, and the message counts as acknowledged."""
        require_time_ordered("message_uuid", message_uuid)
        require_time_ordered("acknowledgement_uuid", acknowledgement_uuid)
        directory = self._stream(stream) / ACKNOWLEDGEMENTS
        with exclusive_lock(directory):
            if message_uuid in self.acknowledged(stream):
                raise AlreadyAcknowledged(f"the message {message_uuid} is already acknowledged, so it is not acted on again")
            path = directory / f"{message_uuid}-{acknowledgement_uuid}.yaml"
            create_atomically(path, text)
        return path


def transport_at(address: str) -> MessageTransport:
    """The transport an address names. Today only `file:` addresses, a queue on this machine's file system."""
    parsed = urlparse(address)
    if parsed.scheme != FILE_SCHEME or parsed.netloc not in ("", "localhost") or not parsed.path.startswith("/"):
        raise InvalidArgument(
            f"the message queue address `{address}` is not a file: URL with an absolute path; no other transport exists yet"
        )
    return DirectoryQueue(Path(unquote(parsed.path)))
