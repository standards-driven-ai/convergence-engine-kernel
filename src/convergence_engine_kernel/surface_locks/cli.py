"""engine-surface-lock: take, release and list the surface locks a record states in `locks:`
(pattern:exclusive-surface-lock)."""

import argparse
import datetime
import sys
from pathlib import Path

from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.lint.checks import is_text
from convergence_engine_kernel.surface_locks.locks import (
    DEFAULT_MAX_DURATION_MINUTES,
    Holder,
    all_locks,
    describe,
    lock_directory,
    record_citation,
    release_own,
    stated_surfaces,
    take_all,
)

PATTERN = "pattern:exclusive-surface-lock"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="engine-surface-lock",
        description="Take, release and list the locks on the surfaces a record states in `locks:`, all or none.",
    )
    parser.add_argument("--root", default=".", help="the repository whose git directory holds the locks (default: the current directory)")
    commands = parser.add_subparsers(dest="command", required=True)
    take = commands.add_parser("take", help="take every lock the record states, or none; exits 1 when one is held")
    release = commands.add_parser("release", help="release the record's locks this session holds; exits 1 when another holds one")
    for command in (take, release):
        command.add_argument("--record", required=True, help="the record file whose `locks:` names the surfaces")
        command.add_argument("--session-id", required=True, help="the session that holds the locks")
    take.add_argument("--mode", help="the record's mode being run, when it has modes")
    take.add_argument(
        "--max-duration-minutes",
        type=int,
        default=DEFAULT_MAX_DURATION_MINUTES,
        help=f"how long the work may reasonably hold the locks; an older lock is stale (default: {DEFAULT_MAX_DURATION_MINUTES})",
    )
    commands.add_parser("list", help="list every lock held and whether it is stale")
    return parser


def _record_surfaces(record: Path) -> tuple[str, tuple[str, ...]]:
    """The record's citation and the surfaces its `locks:` names."""
    try:
        text = record.read_text(encoding="utf-8")
    except OSError as error:
        raise InvalidArgument(f"--record {record} cannot be read: {error.strerror}") from error
    front_matter_text = split_front_matter(text).front_matter_text
    parsed = parse_front_matter(front_matter_text) if front_matter_text is not None else None
    if parsed is None or parsed.fields is None:
        raise InvalidArgument(f"--record {record} has no readable front matter")
    return record_citation(parsed.fields, str(record)), stated_surfaces(parsed.fields)


def _take(directory: Path, holder: Holder, surfaces: tuple[str, ...], now: datetime.datetime) -> tuple[int, list[str]]:
    blocking = take_all(directory, surfaces, holder)
    if blocking:
        lines = [f"{holder.record}: took no locks; stop and tell the member ({PATTERN})"]
        return 1, lines + [describe(held, now) for held in blocking]
    return 0, [f"{holder.record}: took {', '.join(surfaces)}"]


def _release(directory: Path, record: str, surfaces: tuple[str, ...], session_id: str, now: datetime.datetime) -> tuple[int, list[str]]:
    others = release_own(directory, surfaces, session_id)
    if others:
        lines = [f"{record}: released this session's locks; these belong to another holder and stay"]
        return 1, lines + [describe(held, now) for held in others]
    return 0, [f"{record}: released {', '.join(surfaces)}"]


def run(argv: list[str] | None = None, now: datetime.datetime | None = None) -> tuple[int, list[str]]:
    """The exit code and the lines to print; raises KernelError for an argument or record that cannot be used."""
    arguments = _parser().parse_args(argv)
    moment = now or datetime.datetime.now(datetime.UTC)
    directory = lock_directory(Path(arguments.root).resolve())
    if arguments.command == "list":
        return 0, [describe(held, moment) for held in all_locks(directory)] or ["no surface locks held"]
    if not is_text(arguments.session_id):
        raise InvalidArgument("--session-id names the session, on one line")
    record, surfaces = _record_surfaces(Path(arguments.record))
    if not surfaces:
        return 0, [f"{record} takes no surface locks"]
    if arguments.command == "release":
        return _release(directory, record, surfaces, arguments.session_id, moment)
    if arguments.max_duration_minutes <= 0:
        raise InvalidArgument("--max-duration-minutes is a whole number of minutes above zero")
    if arguments.mode is not None and not is_text(arguments.mode):
        raise InvalidArgument("--mode names the mode, on one line")
    holder = Holder(arguments.session_id, record, moment, arguments.max_duration_minutes, arguments.mode)
    return _take(directory, holder, surfaces, moment)


def main(argv: list[str] | None = None) -> int:
    try:
        code, lines = run(argv)
    except KernelError as error:
        print(f"engine-surface-lock: {error} ({PATTERN})", file=sys.stderr)
        return 2
    print("\n".join(lines), file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
