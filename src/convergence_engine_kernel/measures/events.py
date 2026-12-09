"""The measure events a session records: one JSON line each, in the main checkout's own ignored directory, so every
worktree of a repository writes to one log and nothing in it is ever committed or sent anywhere."""

import datetime
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.atomic_files import exclusive_lock
from convergence_engine_kernel.errors import InvalidArgument

MEASURES_DIRECTORY = ".engine-measures"
EVENTS_FILE = "events.jsonl"

# Each recorded event's fields and the values each takes; None means free text of one line.
RECORDED_EVENTS: Mapping[str, Mapping[str, frozenset[str] | None]] = {
    "intake": {"attested": frozenset({"full", "partial", "none"}), "reminded_by": None},
    "request": {"outcome": frozenset({"done", "deferred", "declined"}), "flagged_at": frozenset({"start", "end"})},
    "question": {"answered_by": None},
    "blind-readers": {"agreed": frozenset({"yes", "no"})},
}
REQUIRED_FIELDS: Mapping[str, frozenset[str]] = {
    "intake": frozenset({"attested"}),
    "request": frozenset({"outcome"}),
    "question": frozenset({"answered_by"}),
    "blind-readers": frozenset({"agreed"}),
}


@dataclass(frozen=True)
class MeasureEvent:
    event: str
    at: datetime.datetime
    branch: str
    session: str | None
    fields: Mapping[str, str]


def validated_fields(event: str, fields: Mapping[str, str | None]) -> dict[str, str]:
    """The event's fields, each checked against its values; rejected, never coerced."""
    if event not in RECORDED_EVENTS:
        raise InvalidArgument(f"`{event}` is not a recorded measure event ({', '.join(RECORDED_EVENTS)})")
    given = {name: value for name, value in fields.items() if value is not None}
    missing = sorted(REQUIRED_FIELDS[event] - set(given))
    if missing:
        raise InvalidArgument(f"{event} needs {', '.join(missing)}")
    for name, value in given.items():
        allowed = RECORDED_EVENTS[event].get(name, frozenset())
        if name not in RECORDED_EVENTS[event]:
            raise InvalidArgument(f"{event} has no field {name}")
        if allowed is not None and value not in allowed:
            raise InvalidArgument(f"{event} {name} is one of {', '.join(sorted(allowed))}, not `{value}`")
        if allowed is None and (not value.strip() or "\n" in value):
            raise InvalidArgument(f"{event} {name} is one line of text")
    if event == "request" and given.get("outcome") == "done" and "flagged_at" in given:
        raise InvalidArgument("flagged_at says when a deferral or a decline was flagged; a done request has none")
    return given


def measures_directory(main_checkout: Path) -> Path:
    directory = main_checkout / MEASURES_DIRECTORY
    directory.mkdir(exist_ok=True)
    ignore = directory / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    return directory


def append_event(main_checkout: Path, event: MeasureEvent) -> None:
    directory = measures_directory(main_checkout)
    line: dict[str, Any] = {"event": event.event, "at": event.at.isoformat(timespec="seconds"), "branch": event.branch}
    if event.session:
        line["session"] = event.session
    line |= dict(event.fields)
    with exclusive_lock(directory), (directory / EVENTS_FILE).open("a", encoding="utf-8") as log:
        log.write(json.dumps(line, ensure_ascii=False) + "\n")


def read_events(main_checkout: Path) -> list[MeasureEvent]:
    """Every event recorded; a line that is not one is skipped, since the log is only ever appended to by this Python module."""
    path = main_checkout / MEASURES_DIRECTORY / EVENTS_FILE
    if not path.is_file():
        return []
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            raw = json.loads(line)
            at = datetime.datetime.fromisoformat(raw.pop("at"))
            event, branch, session = raw.pop("event"), raw.pop("branch"), raw.pop("session", None)
        except ValueError, KeyError, TypeError, AttributeError:
            continue
        events.append(MeasureEvent(str(event), at, str(branch), session, {str(k): str(v) for k, v in raw.items()}))
    return events
