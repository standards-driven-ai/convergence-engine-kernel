"""What a session does with a procedure: start a run, record a step, ask what it still owes; and what lint checks."""

import datetime
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from convergence_engine_kernel.errors import DocumentExists, InvalidArgument
from convergence_engine_kernel.identity import mint_time_ordered_uuid
from convergence_engine_kernel.lint.checks import is_text
from convergence_engine_kernel.procedures.definitions import Procedure, resolve_procedure
from convergence_engine_kernel.procedures.runs import (
    PROCEDURE_RUN_DIRECTORY,
    PendingStep,
    ProcedureRun,
    StepChange,
    branch_choice,
    changed_steps,
    item_list,
    items_appended,
    items_appended_in,
    pending_steps,
    run_file_name,
    run_problems,
    run_times_not_in_utc,
    runs_started_in,
    state_change,
    until_holds,
)
from convergence_engine_kernel.procedures.store import (
    PROCEDURE_RUN_CHECK,
    Problem,
    ProcedureSet,
    create_run,
    is_run_path,
    load_procedure_set,
    load_procedures,
    load_run,
    runs_locked,
    write_run,
)


@dataclass(frozen=True)
class OpenRun:
    run: ProcedureRun
    pending: tuple[PendingStep, ...]
    procedure: Procedure | None = None  # None when it does not resolve
    unresolved: str | None = None  # why its procedure cannot be read; the run then owes what nobody can name yet


@dataclass(frozen=True)
class UnreadableRun:
    """A file in the runs' directory that is not a readable run. Whose run it is cannot be known, so it is owed by
    every session until it is repaired."""

    path: str
    problems: tuple[str, ...]


def procedure_set_problems(procedure_set: ProcedureSet) -> list[Problem]:
    """Every problem with the repository's procedures and runs: each file on its own, then read together."""
    problems = list(procedure_set.problems)
    for slug in sorted(procedure_set.local_slugs):
        _, found = resolve_procedure(slug, procedure_set.declarations)
        problems += [Problem("PROCEDURE", procedure_set.declarations[slug].path, problem) for problem in found]
    paths_by_uuid: dict[str, list[str]] = {}
    for run in procedure_set.runs:
        paths_by_uuid.setdefault(run.procedure_run_uuid, []).append(run.path)
        procedure, found = resolve_procedure(run.procedure_slug, procedure_set.declarations)
        if procedure is None:
            problems.append(Problem("PROCEDURE_RUN", run.path, f"procedure `{run.procedure_slug}` does not resolve: {'; '.join(found)}"))
            continue
        problems += [Problem("PROCEDURE_RUN", run.path, problem) for problem in run_problems(run, procedure)]
    for run in procedure_set.runs:
        problems += [Problem("TIME_IN_UTC", run.path, problem) for problem in run_times_not_in_utc(run)]
    duplicated = [paths for paths in paths_by_uuid.values() if len(paths) > 1]
    problems += [Problem("UUID_UNIQUE", paths[0], f"the same UUID is used by {', '.join(paths)}") for paths in duplicated]
    return problems


def _procedure(procedure_set: ProcedureSet, procedure_slug: str) -> Procedure:
    procedure, problems = resolve_procedure(procedure_slug, procedure_set.declarations)
    if procedure is None:
        raise InvalidArgument(f"procedure `{procedure_slug}` cannot be used: {'; '.join(problems)}")
    return procedure


def start_run(
    root: Path,
    procedure_slug: str,
    session_id: str,
    now: Callable[[], datetime.datetime] = lambda: datetime.datetime.now(datetime.UTC),
    mint: Callable[[], str] = mint_time_ordered_uuid,
) -> Path:
    if not is_text(session_id):
        raise InvalidArgument("--session-id names the session starting the run, on one line")
    _procedure(load_procedures(root), procedure_slug)
    started_at = now().astimezone(datetime.UTC).replace(microsecond=0)
    procedure_run_uuid = mint()
    path = f"{PROCEDURE_RUN_DIRECTORY}/{run_file_name(started_at, procedure_slug, procedure_run_uuid)}"
    try:
        return create_run(root, ProcedureRun(path, procedure_run_uuid, procedure_slug, started_at, session_id, {}))
    except FileExistsError:
        raise DocumentExists(f"{path} already exists: the minted UUID names a run already; start the run again") from None


def record_step(root: Path, run_path: str, step_path: str, state: str, reason: str | None) -> Path:
    """Record a step's state; on a step holding steps of its own, only a skip of the whole step."""
    return _change_run(root, run_path, step_path, lambda procedure: state_change(state, reason))


def choose_branch(root: Path, run_path: str, step_path: str, branch: str) -> Path:
    """Record the branch a branching step takes; it may be chosen again until a step is recorded in it."""
    return _change_run(root, run_path, step_path, lambda procedure: branch_choice(procedure, branch))


def record_items(root: Path, run_path: str, step_path: str, items: list[str]) -> Path:
    """Record the items a per-item step runs for; the list may be recorded again until a step is recorded for one."""
    return _change_run(root, run_path, step_path, lambda procedure: item_list(procedure, items))


def append_items(
    root: Path,
    run_path: str,
    step_path: str,
    items: list[str],
    session_id: str,
    now: Callable[[], datetime.datetime] = lambda: datetime.datetime.now(datetime.UTC),
) -> Path:
    """Append items to a per-item step's list while the run proceeds, recording the session and the time; items
    already listed stay, and the appending session owes the appended items' steps as well as the run's starter."""
    if not is_text(session_id):
        raise InvalidArgument("--session-id names the session appending the items, on one line")
    appended_at = now().astimezone(datetime.UTC).replace(microsecond=0)
    return _change_run(root, run_path, step_path, lambda procedure: items_appended(items, session_id, appended_at))


def record_until_held(root: Path, run_path: str, step_path: str) -> Path:
    """Record that a repeating step's until holds after its last repetition, which ends it."""
    return _change_run(root, run_path, step_path, lambda procedure: until_holds)


def _readable_run(root: Path, run_path: str) -> ProcedureRun:
    if not is_run_path(run_path):
        raise InvalidArgument(f"{run_path} does not name a run: RUN names a run file in {PROCEDURE_RUN_DIRECTORY}/, as start prints it")
    run, problems = load_run(root, run_path)
    if run is None:
        raise InvalidArgument(f"{run_path} is not a readable procedure run: {'; '.join(problems)}")
    return run


def _change_run(root: Path, run_path: str, step_path: str, change_for: Callable[[Procedure], StepChange]) -> Path:
    """Make one change to a run under the runs' lock, refusing it, unwritten, when it adds a problem to the run."""
    with runs_locked(root):
        run = _readable_run(root, run_path)
        procedure = _procedure(load_procedures(root), run.procedure_slug)
        changed = replace(run, recorded_steps=changed_steps(procedure, run.recorded_steps, step_path, change_for(procedure)))
        known = set(run_problems(run, procedure))
        added = [problem for problem in run_problems(changed, procedure) if problem not in known]
        if added:
            raise InvalidArgument("; ".join(added))
        return write_run(root, changed)


def unreadable_runs(procedure_set: ProcedureSet) -> list[UnreadableRun]:
    problems_by_path: dict[str, list[str]] = {}
    for problem in procedure_set.problems:
        if problem.check_id == PROCEDURE_RUN_CHECK:
            problems_by_path.setdefault(problem.path, []).append(problem.message)
    return [UnreadableRun(path, tuple(problems)) for path, problems in sorted(problems_by_path.items())]


def open_runs(root: Path, session_id: str) -> list[OpenRun | UnreadableRun]:
    """What the stop guard blocks on: every run file that cannot be read, which may be this session's (fail closed);
    then the runs this session started that still have pending steps or whose procedure cannot be read; then, in runs
    another session started, the open steps of the items this session appended."""
    procedure_set = load_procedure_set(root)
    found: list[OpenRun | UnreadableRun] = list(unreadable_runs(procedure_set))
    started = {run.procedure_run_uuid for run in runs_started_in(session_id, procedure_set.runs)}
    for run in procedure_set.runs:
        is_started = run.procedure_run_uuid in started
        appended_prefixes = () if is_started else tuple(items_appended_in(run, session_id))
        if not is_started and not appended_prefixes:
            continue
        procedure, problems = resolve_procedure(run.procedure_slug, procedure_set.declarations)
        if procedure is None:
            found.append(OpenRun(run, (), unresolved=f"procedure `{run.procedure_slug}` does not resolve: {'; '.join(problems)}"))
            continue
        pending = pending_steps(run, procedure)
        if appended_prefixes:
            pending = [step for step in pending if step.step_path.startswith(appended_prefixes)]
        if pending:
            found.append(OpenRun(run, tuple(pending), procedure))
    return found
