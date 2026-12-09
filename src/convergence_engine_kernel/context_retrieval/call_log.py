"""The call log: one line per command, in the index's own ignored directory, so what the tool gave can be set beside what
a session went on to change (the miss log). It holds subjects and query words, so it never leaves that directory."""

import datetime
import json
from collections.abc import Iterable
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


def append_call(
    root: Path, command: str, subject: str, paths: Iterable[str], characters: int, now: datetime.datetime | None = None
) -> None:
    moment = (now or datetime.datetime.now(datetime.UTC)).isoformat(timespec="seconds")
    entry = {"at": moment, "command": command, "subject": subject, "paths": sorted(set(paths)), "characters": characters}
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
