"""The transport: where a message queue's streams are kept, behind an interface that names a request, an engine and a
direction and never a path or a host, so a transport that crosses machines can replace this one without changing a caller.

Only this Python module knows the file layout. A queue is a directory; each stream is written by one party and acknowledged by
the other, and nobody moves or edits a file another wrote:

    {queue}/{request}/{engine}/{direction}/messages/{sequence, six digits}-{message_uuid}.md   written by the sender
    {queue}/{request}/{engine}/{direction}/acknowledgements/{message_uuid}.yaml               written by the receiver

A message or an acknowledgement is written whole beside its name and then put in place (`atomic_files`), so a reader
sees it whole or not at all. The sender's sequence is assigned under the stream's lock, so it counts from 1 with no gaps.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import unquote, urlparse

from convergence_engine_kernel.atomic_files import create_atomically, exclusive_lock
from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.messages.compose import IDENTIFIER, TO_ENGINE, TO_STEWARD

DIRECTIONS = frozenset({TO_STEWARD, TO_ENGINE})
MESSAGES = "messages"
ACKNOWLEDGEMENTS = "acknowledgements"
SEQUENCE_DIGITS = 6
_MESSAGE_NAME = re.compile(r"^(\d{6})-([0-9a-f-]{36})\.md$")
_ACKNOWLEDGEMENT_NAME = re.compile(r"^([0-9a-f-]{36})\.yaml$")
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
    sequence: int
    message_uuid: str
    text: str


class MessageTransport(Protocol):
    def append_message(self, stream: StreamAddress, message_uuid: str, render: Callable[[int], str]) -> StoredMessage:
        """Assign the stream's next sequence, render the message with it, and put it in place whole."""
        ...

    def messages(self, stream: StreamAddress) -> list[StoredMessage]:
        """Every message in the stream, in sequence order."""
        ...

    def acknowledged(self, stream: StreamAddress) -> frozenset[str]:
        """The identifiers of the stream's messages that have an acknowledgement."""
        ...

    def add_acknowledgement(self, stream: StreamAddress, message_uuid: str, text: str) -> None:
        """Put the receiver's acknowledgement in place; raises AlreadyAcknowledged when one exists."""
        ...


def require_address(stream: StreamAddress) -> None:
    for name, value in (("request", stream.request), ("engine", stream.engine)):
        if not IDENTIFIER.match(value):
            raise InvalidArgument(f"the {name} `{value}` is not an identifier (a UUID or a slug)")
    if stream.direction not in DIRECTIONS:
        raise InvalidArgument(f"the direction `{stream.direction}` is not one of {', '.join(sorted(DIRECTIONS))}")


@dataclass(frozen=True)
class DirectoryQueue:
    """A message queue on a file system the sender and the receiver share."""

    root: Path

    def _stream(self, stream: StreamAddress) -> Path:
        require_address(stream)
        return self.root / stream.request / stream.engine / stream.direction

    def append_message(self, stream: StreamAddress, message_uuid: str, render: Callable[[int], str]) -> StoredMessage:
        directory = self._stream(stream) / MESSAGES
        with exclusive_lock(directory):
            sequence = len(self._message_names(directory)) + 1
            text = render(sequence)
            create_atomically(directory / f"{sequence:0{SEQUENCE_DIGITS}d}-{message_uuid}.md", text)
        return StoredMessage(sequence, message_uuid, text)

    @staticmethod
    def _message_names(directory: Path) -> list[re.Match[str]]:
        if not directory.is_dir():
            return []
        return sorted(
            (match for path in directory.iterdir() if (match := _MESSAGE_NAME.match(path.name))), key=lambda match: match.group(0)
        )

    def messages(self, stream: StreamAddress) -> list[StoredMessage]:
        directory = self._stream(stream) / MESSAGES
        return [
            StoredMessage(int(match.group(1)), match.group(2), (directory / match.group(0)).read_text(encoding="utf-8"))
            for match in self._message_names(directory)
        ]

    def acknowledged(self, stream: StreamAddress) -> frozenset[str]:
        directory = self._stream(stream) / ACKNOWLEDGEMENTS
        if not directory.is_dir():
            return frozenset()
        return frozenset(match.group(1) for path in directory.iterdir() if (match := _ACKNOWLEDGEMENT_NAME.match(path.name)))

    def add_acknowledgement(self, stream: StreamAddress, message_uuid: str, text: str) -> None:
        try:
            create_atomically(self._stream(stream) / ACKNOWLEDGEMENTS / f"{message_uuid}.yaml", text)
        except FileExistsError:
            raise AlreadyAcknowledged(f"the message {message_uuid} is already acknowledged, so it is not acted on again") from None


def transport_at(address: str) -> MessageTransport:
    """The transport an address names. Today only `file:` addresses, a queue on this machine's file system."""
    parsed = urlparse(address)
    if parsed.scheme != FILE_SCHEME or parsed.netloc not in ("", "localhost") or not parsed.path.startswith("/"):
        raise InvalidArgument(
            f"the message queue address `{address}` is not a file: URL with an absolute path; no other transport exists yet"
        )
    return DirectoryQueue(Path(unquote(parsed.path)))
