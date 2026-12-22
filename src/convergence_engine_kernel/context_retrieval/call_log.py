"""The call log: one line per command, in the index's own ignored directory, so what the tool gave can be set beside what
a session went on to change (the miss log). It holds subjects and query words, so it never leaves that directory.

A call made with `--known <session>` also logs the session's name and each item whose text it delivered, with a digest of
that text, so a later call naming the same session lists those items by ID without their text again. A session is named
by its caller, never read from a harness or an environment variable: the tool cannot see which conversation a call
belongs to, and several sessions may share one repository's log.
"""

import datetime
import hashlib
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.context_retrieval.files import CALL_LOG_FILE, index_directory


@dataclass(frozen=True)
class Call:
    at: datetime.datetime
    command: str
    subject: str
    paths: tuple[str, ...]
    characters: int


def text_digest(text: str) -> str:
    """What identifies a delivered text: the item's text changed, the digest changed, and it is delivered again. Trailing
    blank space is not the text, so the same text read by `read` and by `gather` has one digest."""
    return hashlib.sha256(text.rstrip().encode("utf-8")).hexdigest()[:16]


def append_call(
    root: Path,
    command: str,
    subject: str,
    paths: Iterable[str],
    characters: int,
    now: datetime.datetime | None = None,
    session: str | None = None,
    delivered: Mapping[str, str] | None = None,
) -> None:
    """One line for the call; with a session, the items it delivered text for (item key -> digest of that text)."""
    moment = (now or datetime.datetime.now(datetime.UTC)).isoformat(timespec="seconds")
    entry: dict[str, object] = {"at": moment, "command": command, "subject": subject, "paths": sorted(set(paths)), "characters": characters}
    if session is not None:
        entry["session"] = session
        entry["delivered"] = dict(sorted((delivered or {}).items()))
    with (index_directory(root) / CALL_LOG_FILE).open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry, ensure_ascii=False) + "\n")


def calls_since(root: Path, since: datetime.datetime) -> list[Call]:
    path = index_directory(root) / CALL_LOG_FILE
    if not path.is_file():
        return []
    calls = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(line)
            at = datetime.datetime.fromisoformat(entry["at"])
        except ValueError, KeyError, TypeError:
            continue
        if at >= since:
            calls.append(
                Call(
                    at, str(entry["command"]), str(entry.get("subject", "")), tuple(entry.get("paths", [])), int(entry.get("characters", 0))
                )
            )
    return calls


def misses(changed: Iterable[str], calls: list[Call]) -> list[str]:
    """Files a change touched that no call gave."""
    given = {path for call in calls for path in call.paths}
    return sorted(set(changed) - given)


def delivered_in_session(root: Path, session: str) -> dict[str, str]:
    """Each item whose text a call naming this session delivered, with the digest of the text it delivered last."""
    path = index_directory(root) / CALL_LOG_FILE
    if not path.is_file():
        return {}
    found: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("session") == session and isinstance(entry.get("delivered"), dict):
            found.update({str(key): str(digest) for key, digest in entry["delivered"].items()})
    return found
