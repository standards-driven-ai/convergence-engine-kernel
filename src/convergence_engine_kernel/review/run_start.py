"""When a battery run began: `engine-review start-run` records it as the run begins, and `new-run-log` reads it as the run
log's `ran_at` and then ends the run, so each run has one log and its time is never given by hand. Each function touches only
the one run-start file it is given."""

import datetime
from pathlib import Path

from convergence_engine_kernel.atomic_files import create_atomically
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.utc_times import as_aware_time, utc_text


def record_run_start(path: Path, started_at: datetime.datetime) -> None:
    """Record `started_at` as the run's start; refused while an earlier run's start is recorded and not yet logged."""
    try:
        create_atomically(path, utc_text(started_at.replace(microsecond=0)) + "\n")
    except FileExistsError:
        raise InvalidArgument(
            f"a run started at {path.read_text(encoding='utf-8').strip()} has no run log yet: log it with `new-run-log`, "
            f"or, if that run was abandoned, remove {path} and start again"
        ) from None


def recorded_run_start(path: Path) -> datetime.datetime:
    """The recorded start of the run being logged; refused when no run was started."""
    if not path.is_file():
        raise InvalidArgument("no run was started on this branch: run `start-run` when the battery begins, then log the run")
    started_at = as_aware_time(path.read_text(encoding="utf-8").strip())
    if started_at is None:
        raise InvalidArgument(f"{path} holds no time in UTC; remove it and start the run again")
    return started_at


def end_run(path: Path) -> None:
    """The run is logged: forget its start, so it cannot be logged twice."""
    path.unlink()
