"""The call log: one line per command, in the index's own ignored directory, so what the tool gave can be set beside what
a session went on to change (the miss log). It holds subjects and query words, so it never leaves that directory.

A `gather` call whose recipe's set is decided also logs how its text budget was used (`BudgetUse`): the budget, the
estimated tokens of every text its steps take and of those it gave, and the items whose text it withheld. Set beside the
calls that follow, that tells whether the budget is right: a withheld item a later `read` of the same session asks for
was needed, so the budget was too small for that work; an answer longer than the harness shows a session inline was too
large; a budget that seldom withholds anything and stays inline is right.

A call made with `--known <session>` also logs the session's name and each item whose text it delivered, with a digest of
that text, so a later call naming the same session lists those items by ID without their text again; a `gather` call
also logs a digest of each manifest row it listed, so a later call of the session leaves those rows out. A session is named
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


@dataclass(frozen=True)
class BudgetUse:
    item_set: str  # the recipe's set: `decided`
    budget_tokens: int
    texts_tokens: int  # every text the steps take, estimated
    given_tokens: int  # the texts the call gave, estimated
    withheld: tuple[str, ...]  # the keys of items whose text the budget left out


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
    budget: BudgetUse | None = None,
    listed: Iterable[str] | None = None,
) -> None:
    """One line for the call; with a session, the items it delivered text for (item key -> digest of that text) and the
    digests of the manifest rows it listed; with a budget, how it was used."""
    moment = (now or datetime.datetime.now(datetime.UTC)).isoformat(timespec="seconds")
    entry: dict[str, object] = {"at": moment, "command": command, "subject": subject, "paths": sorted(set(paths)), "characters": characters}
    if session is not None:
        entry["session"] = session
        entry["delivered"] = dict(sorted((delivered or {}).items()))
        if listed is not None:
            entry["listed"] = sorted(set(listed))
    if budget is not None:
        entry["budget"] = {
            "item_set": budget.item_set,
            "budget_tokens": budget.budget_tokens,
            "texts_tokens": budget.texts_tokens,
            "given_tokens": budget.given_tokens,
            "withheld": list(budget.withheld),
        }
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


def _session_entries(root: Path, session: str) -> list[dict[str, object]]:
    path = index_directory(root) / CALL_LOG_FILE
    if not path.is_file():
        return []
    found = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("session") == session:
            found.append(entry)
    return found


def delivered_in_session(root: Path, session: str) -> dict[str, str]:
    """Each item whose text a call naming this session delivered, with the digest of the text it delivered last."""
    found: dict[str, str] = {}
    for entry in _session_entries(root, session):
        delivered = entry.get("delivered")
        if isinstance(delivered, dict):
            found.update({str(key): str(digest) for key, digest in delivered.items()})
    return found


def listed_in_session(root: Path, session: str) -> set[str]:
    """The digest of every manifest row a call naming this session listed."""
    found: set[str] = set()
    for entry in _session_entries(root, session):
        listed = entry.get("listed")
        if isinstance(listed, list):
            found.update(str(digest) for digest in listed)
    return found
