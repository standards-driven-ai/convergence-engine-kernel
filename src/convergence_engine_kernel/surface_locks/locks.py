"""The locks a record states, the lock files that hold them, and taking and releasing them all or none.

A lock is a file, `{git common directory}/engine-surface-locks/{surface}.lock`, in the repository the session works
in, so every worktree of that repository on the machine sees it and nothing commits it. A lock that exists is never
deleted here unless its own session releases it: whether a stale lock's holder still runs is for a member to decide.
"""

import datetime
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from convergence_engine_kernel.atomic_files import create_atomically
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.review.git import git
from convergence_engine_kernel.utc_times import UTCTimeDumper, as_aware_time, utc_text
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

LOCKS_DIRECTORY = "engine-surface-locks"
LOCK_SUFFIX = ".lock"
NO_LOCKS = "none"
DEFAULT_MAX_DURATION_MINUTES = 60  # pattern:exclusive-surface-lock § Shape, The Lock File
SURFACE_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LOCKS_SHAPE = "`locks:` holds `none` or a list of distinct surface names (lowercase words joined by hyphens, never `none`)"


class LocksNotStated(InvalidArgument):
    """The record does not state `locks:` as `none` or a list of surface names."""


@dataclass(frozen=True)
class Holder:
    session_id: str
    record: str
    acquired_at: datetime.datetime
    max_duration_minutes: int
    mode: str | None = None


@dataclass(frozen=True)
class HeldLock:
    surface: str
    holder: Holder | None  # None when the file cannot be read as a lock


# Pure


def locks_are_stated(value: object) -> bool:
    """Whether a `locks:` value is `none` or a non-empty list of distinct surface names."""
    if value == NO_LOCKS:
        return True
    if not isinstance(value, list) or not value:
        return False
    names = [name for name in value if isinstance(name, str) and name != NO_LOCKS and SURFACE_NAME.match(name)]
    return len(names) == len(value) and len(set(names)) == len(names)


def stated_surfaces(front_matter: Mapping[str, Any] | None) -> tuple[str, ...]:
    """The surfaces a record's `locks:` names; `none` names no surface."""
    value = (front_matter or {}).get("locks")
    if not locks_are_stated(value):
        raise LocksNotStated(LOCKS_SHAPE)
    return tuple(value) if isinstance(value, list) else ()


def record_citation(front_matter: Mapping[str, Any], fallback: str) -> str:
    """The record as prose cites it, `{kind}:{slug}`, from its first `{kind}_slug` field; `fallback` when it has none."""
    for key, value in front_matter.items():
        if key.endswith("_slug") and isinstance(value, str) and value:
            return f"{key.removesuffix('_slug').replace('_', '-')}:{value}"
    return fallback


def lock_text(holder: Holder) -> str:
    fields: dict[str, Any] = {
        "session_id": holder.session_id,
        "record": holder.record,
        "acquired_at": holder.acquired_at,
        "max_duration_minutes": holder.max_duration_minutes,
    }
    if holder.mode is not None:
        fields["mode"] = holder.mode
    return yaml.dump(fields, Dumper=UTCTimeDumper, sort_keys=False, allow_unicode=True)


def holder_from(data: object) -> Holder | None:
    """The holder a lock file records, or None when it is not a lock's shape."""
    if not isinstance(data, dict):
        return None
    acquired_at = as_aware_time(data.get("acquired_at"))
    minutes = data.get("max_duration_minutes")
    session_id, record, mode = data.get("session_id"), data.get("record"), data.get("mode")
    if acquired_at is None or isinstance(minutes, bool) or not isinstance(minutes, int) or minutes <= 0:
        return None
    if not isinstance(session_id, str) or not isinstance(record, str) or not (mode is None or isinstance(mode, str)):
        return None
    return Holder(session_id, record, acquired_at, minutes, mode)


def is_stale(held: HeldLock, now: datetime.datetime) -> bool:
    """Older than its holder's `max_duration_minutes`; an unreadable lock counts as stale, so it is reported, never used."""
    if held.holder is None:
        return True
    return now - held.holder.acquired_at > datetime.timedelta(minutes=held.holder.max_duration_minutes)


def describe(held: HeldLock, now: datetime.datetime) -> str:
    if held.holder is None:
        return f"{held.surface}: unreadable lock file; ask a member before removing it"
    holder = held.holder
    state = "stale" if is_stale(held, now) else "busy"
    mode = f", {holder.mode} mode" if holder.mode is not None else ""
    return (
        f"{held.surface}: {state}, held by session {holder.session_id!r} for {holder.record}{mode} "
        f"since {utc_text(holder.acquired_at)}, at most {holder.max_duration_minutes} min"
    )


# Effects


def lock_directory(root: Path) -> Path:
    """The locks' directory in the git common directory of the repository `root` is in, shared by its worktrees."""
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return Path(common) / LOCKS_DIRECTORY


def create_lock(path: Path, text: str) -> bool:
    """Create the lock file whole, only if it does not exist; False when it already does."""
    try:
        create_atomically(path, text)
    except FileExistsError:
        return False
    return True


def read_lock(path: Path) -> HeldLock | None:
    """The lock at `path`, or None when no lock exists there."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    try:
        data = load_yaml(text)
    except YAMLError:
        data = None
    return HeldLock(path.name.removesuffix(LOCK_SUFFIX), holder_from(data))


def remove_lock(path: Path) -> None:
    path.unlink(missing_ok=True)


# Composed


def lock_path(directory: Path, surface: str) -> Path:
    return directory / f"{surface}{LOCK_SUFFIX}"


def take_all(directory: Path, surfaces: Sequence[str], holder: Holder) -> list[HeldLock]:
    """Take every surface's lock, or none. On the first one already held, release those just taken and return every
    lock in the way, so the member sees the whole picture; an empty list means all were taken."""
    text = lock_text(holder)
    taken: list[str] = []
    for surface in surfaces:
        if create_lock(lock_path(directory, surface), text):
            taken.append(surface)
            continue
        for done in taken:
            remove_lock(lock_path(directory, done))
        return [held for name in surfaces if name not in taken and (held := read_lock(lock_path(directory, name))) is not None]
    return []


def release_own(directory: Path, surfaces: Sequence[str], session_id: str) -> list[HeldLock]:
    """Delete the surfaces' locks this session holds; return those another holder has, which stay."""
    others: list[HeldLock] = []
    for surface in surfaces:
        held = read_lock(lock_path(directory, surface))
        if held is None:
            continue
        if held.holder is not None and held.holder.session_id == session_id:
            remove_lock(lock_path(directory, surface))
        else:
            others.append(held)
    return others


def all_locks(directory: Path) -> list[HeldLock]:
    if not directory.is_dir():
        return []
    return [held for path in sorted(directory.glob(f"*{LOCK_SUFFIX}")) if (held := read_lock(path)) is not None]
