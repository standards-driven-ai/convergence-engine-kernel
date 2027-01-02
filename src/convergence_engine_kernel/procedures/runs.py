"""One run of a procedure: who started it, and where each step stands. Pure.

A run records each step it has carried out or skipped; a step it does not record is pending. A step that holds steps
of its own records its structure instead: the branch it took and that branch's steps, each repetition's steps, or
each item's steps; an item appended to the list while the run proceeds also records who appended it and when. A
step is named by its path: its slug, and inside a structure the structure's slug, the branch,
repetition (from 1) or item, then the inner step's slug (`route/approved/publish`, `review/2/read`). Only the runs a
session started are that session's to finish, so the run names the session that started it.
"""

import datetime
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.document_kinds import SLUG_PATTERN, kernel_declared_kind
from convergence_engine_kernel.errors import InvalidArgument
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.checks import is_text
from convergence_engine_kernel.procedures.definitions import (
    DONE,
    SKIPPED,
    Branches,
    ForEach,
    Procedure,
    ProcedureStep,
    Repeat,
    steps_in_order,
)
from convergence_engine_kernel.utc_times import as_aware_time, is_utc, not_in_utc_message

_PROCEDURE_RUN = kernel_declared_kind("procedure_run")  # the kind's fields and home: document-kinds.yaml
PROCEDURE_RUN_DIRECTORY = str(PurePosixPath(_PROCEDURE_RUN.homes[0]).parent)
PROCEDURE_RUN_UUID_VERSION = _PROCEDURE_RUN.uuid_version
PROCEDURE_RUN_FIELDS = _PROCEDURE_RUN.allowed_fields
STEP_RECORD_FIELDS = ("state", "reason")
BRANCH_RECORD_FIELDS = ("branch", "recorded_steps")
REPEAT_RECORD_FIELDS = ("repetitions", "until_held")
ITEMS_RECORD_FIELDS = ("items",)
APPENDED_ITEMS_FIELD = "appended_items"
APPENDED_ITEM_FIELDS = ("item_slug", "appended_at", "appended_in_session_id")
PATH_SEPARATOR = "/"
_REPETITION_NUMBER = re.compile(r"^[1-9][0-9]*$")

# What a pending step owes: a state, the branch it takes, its list of items, or the next repetition (or its until).
OWES_STATE = "state"
OWES_BRANCH = "branch"
OWES_ITEMS = "items"
OWES_REPETITION = "repetition"


@dataclass(frozen=True)
class StepRecord:
    """A step's state; on a step holding steps of its own, only a skip of the whole step, or `pending`."""

    state: str
    reason: str | None = None


@dataclass(frozen=True)
class BranchRecord:
    branch: str
    recorded_steps: Mapping[str, RecordedStep]  # the chosen branch's steps


@dataclass(frozen=True)
class RepeatRecord:
    repetitions: tuple[Mapping[str, RecordedStep], ...]  # each repetition's steps, in order; never empty in a run file
    until_held: bool = False  # the run recorded that the repeat's `until` holds after its last repetition


@dataclass(frozen=True)
class AppendedItem:
    """An item added to a per-item step's list after the list was first recorded: which, when, and by which session."""

    item_slug: str
    appended_at: datetime.datetime
    appended_in_session_id: str


@dataclass(frozen=True)
class ItemsRecord:
    items: Mapping[str, Mapping[str, RecordedStep]]  # each item, by its slug, to its steps; appended items included
    appended: tuple[AppendedItem, ...] = ()  # the items appended to the list, in the order they were appended


type RecordedStep = StepRecord | BranchRecord | RepeatRecord | ItemsRecord
type RecordedSteps = Mapping[str, RecordedStep]
_RECORD_OF_STRUCTURE: dict[type, type] = {Branches: BranchRecord, Repeat: RepeatRecord, ForEach: ItemsRecord}
_FORM_NAMES: dict[type, str] = {StepRecord: "a state", BranchRecord: "a branch", RepeatRecord: "repetitions", ItemsRecord: "items"}
_STRUCTURE_NAMES: dict[type, str] = {Branches: "branches", Repeat: "a repeat", ForEach: "a for_each"}


@dataclass(frozen=True)
class ProcedureRun:
    path: str
    procedure_run_uuid: str
    procedure_slug: str
    started_at: datetime.datetime
    started_in_session_id: str
    recorded_steps: RecordedSteps


@dataclass(frozen=True)
class PendingStep:
    step_path: str
    waiting_on: tuple[str, ...]  # the paths of open steps it waits on; empty when it can be carried out now
    owes: str = OWES_STATE
    choices: tuple[str, ...] = ()  # the branches to choose from, when it owes a branch
    until: str | None = None  # when it owes a repetition: the condition whose holding ends the repeat instead


def run_file_name(started_at: datetime.datetime, procedure_slug: str, procedure_run_uuid: str) -> str:
    """`{YYYY-MM-DD}-{HHMM}-{procedure-slug}-{procedure-run-uuid}.yaml`, by `started_at` in UTC. The UUID tells apart
    runs started in the same minute, in one checkout or in several whose runs later merge."""
    return f"{started_at.astimezone(datetime.UTC).strftime('%Y-%m-%d-%H%M')}-{procedure_slug}-{procedure_run_uuid}.yaml"


def _is_slug(value: Any) -> bool:
    return isinstance(value, str) and bool(SLUG_PATTERN.match(value))


def _recorded_steps_shape_problems(raw: Any, where: str) -> list[str]:
    if not isinstance(raw, dict):
        return [f"{where} maps each recorded step to its state; {{}} before any is recorded"]
    return [problem for step_slug, entry in raw.items() for problem in _entry_shape_problems(step_slug, entry, where)]


def _entry_shape_problems(step_slug: Any, entry: Any, where: str) -> list[str]:
    if not _is_slug(step_slug):
        return [f"{where}: `{step_slug}` is not a step slug"]
    at = f"{where}.{step_slug}"
    keys = set(entry) if isinstance(entry, dict) else set()
    if "state" in keys and keys <= set(STEP_RECORD_FIELDS):
        if not _is_slug(entry["state"]):
            return [f"{at}.state is a state slug"]
        if "reason" in entry and not _is_slug(entry["reason"]):
            return [f"{at}.reason is a skip reason's slug"]
        return []
    if keys == set(BRANCH_RECORD_FIELDS):
        problems = [] if _is_slug(entry["branch"]) else [f"{at}.branch is a branch's slug"]
        return problems + _recorded_steps_shape_problems(entry["recorded_steps"], f"{at}.recorded_steps")
    if "repetitions" in keys and keys <= set(REPEAT_RECORD_FIELDS):
        repetitions = entry["repetitions"]
        if not isinstance(repetitions, list) or not repetitions:
            return [f"{at}.repetitions lists each repetition's recorded steps, one or more"]
        problems = [] if entry.get("until_held", True) is True else [f"{at}.until_held is true, or absent until the until holds"]
        return problems + [
            problem
            for number, repetition in enumerate(repetitions, start=1)
            for problem in _recorded_steps_shape_problems(repetition, f"{at}.repetitions[{number}]")
        ]
    if "items" in keys and keys <= {*ITEMS_RECORD_FIELDS, APPENDED_ITEMS_FIELD}:
        items = entry["items"]
        if not isinstance(items, dict) or not all(map(_is_slug, items)):
            return [f"{at}.items maps each item, by its slug, to its recorded steps"]
        problems = (
            _appended_items_shape_problems(entry[APPENDED_ITEMS_FIELD], items, f"{at}.{APPENDED_ITEMS_FIELD}")
            if APPENDED_ITEMS_FIELD in entry
            else []
        )
        return problems + [
            problem for item, steps in items.items() for problem in _recorded_steps_shape_problems(steps, f"{at}.items.{item}")
        ]
    return [
        f"{at} holds state (and reason when skipped); or branch and recorded_steps; or repetitions (and until_held); "
        f"or items (and {APPENDED_ITEMS_FIELD})"
    ]


def _appended_items_shape_problems(appended: Any, items: dict[str, Any], at: str) -> list[str]:
    if not isinstance(appended, list) or not appended or not all(isinstance(entry, dict) for entry in appended):
        return [f"{at} lists each appended item, one or more, or is left out"]
    problems = []
    for number, entry in enumerate(appended, start=1):
        if list(entry) != list(APPENDED_ITEM_FIELDS):
            problems.append(f"{at}[{number}] holds exactly {', '.join(APPENDED_ITEM_FIELDS)}, in that order")
            continue
        if not _is_slug(entry["item_slug"]) or entry["item_slug"] not in items:
            problems.append(f"{at}[{number}].item_slug names one of the step's items")
        if as_aware_time(entry["appended_at"]) is None:
            problems.append(f"{at}[{number}].appended_at is a date and time in UTC (ISO 8601)")
        if not is_text(entry["appended_in_session_id"]):
            problems.append(f"{at}[{number}].appended_in_session_id names the session that appended the item, on one line")
    slugs = [entry.get("item_slug") for entry in appended]
    if len(set(map(str, slugs))) != len(slugs):
        problems.append(f"{at} names each appended item once")
    return problems


def run_shape_problems(file_name: str, raw: Any) -> list[str]:
    """What is wrong with one run file on its own, before its procedure is known."""
    if not isinstance(raw, dict):
        return ["a procedure run is a YAML mapping"]
    keys = list(raw)
    if keys != list(PROCEDURE_RUN_FIELDS):
        return [f"holds exactly {', '.join(PROCEDURE_RUN_FIELDS)}, in that order"]
    problems = []
    if uuid_version(raw["procedure_run_uuid"]) != PROCEDURE_RUN_UUID_VERSION:
        problems.append(f"procedure_run_uuid is a lowercase version {PROCEDURE_RUN_UUID_VERSION} UUID")
    if not _is_slug(raw["procedure_slug"]):
        problems.append("procedure_slug names a procedure by its slug")
    started_at = as_aware_time(raw["started_at"])
    if started_at is None:
        problems.append("started_at is a date and time in UTC (ISO 8601)")
    elif not problems and file_name != run_file_name(started_at, raw["procedure_slug"], raw["procedure_run_uuid"]):
        problems.append("the file is named {YYYY-MM-DD}-{HHMM}-{procedure-slug}-{procedure-run-uuid}.yaml, by started_at in UTC")
    if not is_text(raw["started_in_session_id"]):
        problems.append("started_in_session_id names the session that started the run, on one line")
    return problems + _recorded_steps_shape_problems(raw["recorded_steps"], "recorded_steps")


def _recorded_steps_from(raw: dict[str, Any]) -> RecordedSteps:
    return {step_slug: _entry_from(entry) for step_slug, entry in raw.items()}


def _entry_from(entry: dict[str, Any]) -> RecordedStep:
    if "state" in entry:
        return StepRecord(entry["state"], entry.get("reason"))
    if "branch" in entry:
        return BranchRecord(entry["branch"], _recorded_steps_from(entry["recorded_steps"]))
    if "repetitions" in entry:
        return RepeatRecord(tuple(map(_recorded_steps_from, entry["repetitions"])), entry.get("until_held", False))
    appended = tuple(
        AppendedItem(appended["item_slug"], _aware(appended["appended_at"]), appended["appended_in_session_id"])
        for appended in entry.get(APPENDED_ITEMS_FIELD, [])
    )
    return ItemsRecord({item: _recorded_steps_from(steps) for item, steps in entry["items"].items()}, appended)


def _aware(value: Any) -> datetime.datetime:
    moment = as_aware_time(value)
    if moment is None:
        raise ValueError("a run's times are read only after run_shape_problems accepted them")
    return moment


def run_from(path: str, raw: dict[str, Any]) -> ProcedureRun:
    """The run as a value; call only on one `run_shape_problems` found nothing wrong with."""
    return ProcedureRun(
        path=path,
        procedure_run_uuid=raw["procedure_run_uuid"],
        procedure_slug=raw["procedure_slug"],
        started_at=_aware(raw["started_at"]),
        started_in_session_id=raw["started_in_session_id"],
        recorded_steps=_recorded_steps_from(raw["recorded_steps"]),
    )


def recorded_steps_document(recorded_steps: RecordedSteps) -> dict[str, Any]:
    """The recorded steps as the run file holds them."""
    return {step_slug: _entry_document(record) for step_slug, record in recorded_steps.items()}


def _entry_document(record: RecordedStep) -> dict[str, Any]:
    if isinstance(record, StepRecord):
        return {"state": record.state} | ({"reason": record.reason} if record.reason is not None else {})
    if isinstance(record, BranchRecord):
        return {"branch": record.branch, "recorded_steps": recorded_steps_document(record.recorded_steps)}
    if isinstance(record, RepeatRecord):
        repetitions = [recorded_steps_document(repetition) for repetition in record.repetitions]
        return {"repetitions": repetitions} | ({"until_held": True} if record.until_held else {})
    document: dict[str, Any] = {"items": {item: recorded_steps_document(steps) for item, steps in record.items.items()}}
    if record.appended:
        document[APPENDED_ITEMS_FIELD] = [
            {"item_slug": item.item_slug, "appended_at": item.appended_at, "appended_in_session_id": item.appended_in_session_id}
            for item in record.appended
        ]
    return document


def _fits(step: ProcedureStep, record: RecordedStep) -> bool:
    """Whether a record has the form its step's declaration calls for; a state fits every step."""
    if isinstance(record, StepRecord):
        return True
    return step.structure is not None and isinstance(record, _RECORD_OF_STRUCTURE[type(step.structure)])


def is_closed(procedure: Procedure, step: ProcedureStep, record: RecordedStep | None) -> bool:
    """Whether a step is done or skipped: a plain step by its state; a step holding steps by those steps, or a skip."""
    if record is None or not _fits(step, record):
        return False
    if isinstance(record, StepRecord):
        outcome = procedure.outcome_of(record.state)
        return outcome == SKIPPED or (outcome == DONE and step.structure is None)
    if isinstance(record, BranchRecord) and isinstance(step.structure, Branches):
        branch_steps = step.structure.steps_by_branch.get(record.branch)
        return branch_steps is not None and all_closed(procedure, branch_steps, record.recorded_steps)
    if isinstance(record, RepeatRecord) and isinstance(step.structure, Repeat) and record.repetitions:
        last_closed = all_closed(procedure, step.structure.steps, record.repetitions[-1])
        return last_closed and (record.until_held or len(record.repetitions) == step.structure.at_most)
    if isinstance(record, ItemsRecord) and isinstance(step.structure, ForEach):
        return all(all_closed(procedure, step.structure.steps, steps) for steps in record.items.values())
    return False


def all_closed(procedure: Procedure, steps: tuple[ProcedureStep, ...], recorded: RecordedSteps) -> bool:
    return all(is_closed(procedure, step, recorded.get(step.step_slug)) for step in steps)


def _open_waits(
    procedure: Procedure, step: ProcedureStep, steps: tuple[ProcedureStep, ...], recorded: RecordedSteps, prefix: str
) -> list[str]:
    by_slug = {sibling.step_slug: sibling for sibling in steps}
    return [
        prefix + waited for waited in step.after if waited in by_slug and not is_closed(procedure, by_slug[waited], recorded.get(waited))
    ]


def _recorded_problems(procedure: Procedure, steps: tuple[ProcedureStep, ...], recorded: RecordedSteps, prefix: str) -> list[str]:
    by_slug = {step.step_slug: step for step in steps}
    problems = []
    for step_slug, record in recorded.items():
        path = prefix + step_slug
        step = by_slug.get(step_slug)
        if step is None:
            problems.append(f"`{path}` is not a step of procedure `{procedure.procedure_slug}` there")
            continue
        problems += _entry_problems(procedure, step, record, path, _open_waits(procedure, step, steps, recorded, prefix))
    return problems


def _entry_problems(procedure: Procedure, step: ProcedureStep, record: RecordedStep, path: str, waiting: list[str]) -> list[str]:
    if isinstance(record, StepRecord):
        return _state_problems(procedure, step, record, path, waiting)
    if not _fits(step, record):
        declared = (
            f"the step declares {_STRUCTURE_NAMES[type(step.structure)]}" if step.structure is not None else "the step is a plain step"
        )
        return [f"{path} records {_FORM_NAMES[type(record)]}, but {declared}"]
    problems = [f"{path} is begun before {', '.join(waiting)}, which it waits on"] if waiting else []
    if isinstance(record, BranchRecord) and isinstance(step.structure, Branches):
        branch_steps = step.structure.steps_by_branch.get(record.branch)
        if branch_steps is None:
            return [*problems, f"{path}: `{record.branch}` is not a branch of {path}; it has {', '.join(step.structure.steps_by_branch)}"]
        return problems + _recorded_problems(procedure, branch_steps, record.recorded_steps, f"{path}/{record.branch}/")
    if isinstance(record, RepeatRecord) and isinstance(step.structure, Repeat):
        return problems + _repeat_problems(procedure, step.structure, record, path)
    if isinstance(record, ItemsRecord) and isinstance(step.structure, ForEach):
        inner = step.structure.steps
        return problems + [
            problem for item, steps in record.items.items() for problem in _recorded_problems(procedure, inner, steps, f"{path}/{item}/")
        ]
    return problems


def _state_problems(procedure: Procedure, step: ProcedureStep, record: StepRecord, path: str, waiting: list[str]) -> list[str]:
    outcome = procedure.outcome_of(record.state)
    if outcome is None:
        return [f"{path}: `{record.state}` is not a state of procedure `{procedure.procedure_slug}`"]
    if outcome == SKIPPED:
        if record.reason not in procedure.skip_reasons:
            return [f"{path}: a skipped step records a reason from {', '.join(sorted(procedure.skip_reasons))}"]
        return []
    if record.reason is not None:
        return [f"{path}: only a skipped step records a reason"]
    if outcome == DONE and step.structure is not None:
        return [f"{path} is closed by its own steps, never by a state; only a skipped state, skipping it whole, is recorded on it"]
    if outcome == DONE and waiting:
        return [f"{path} is done before {', '.join(waiting)}, which it waits on"]
    return []


def _repeat_problems(procedure: Procedure, repeat: Repeat, record: RepeatRecord, path: str) -> list[str]:
    count = len(record.repetitions)
    problems = []
    if repeat.at_most is not None and count > repeat.at_most:
        problems.append(f"{path} records {count} repetitions, more than its at_most of {repeat.at_most}")
    for number, repetition in enumerate(record.repetitions, start=1):
        problems += _recorded_problems(procedure, repeat.steps, repetition, f"{path}/{number}/")
        if number < count and not all_closed(procedure, repeat.steps, repetition):
            problems.append(f"{path}/{number} is followed by another repetition before its steps are closed")
    if record.until_held and repeat.until is None:
        problems.append(f"{path}: until_held is recorded, but the repeat declares no until")
    elif record.until_held and not all_closed(procedure, repeat.steps, record.repetitions[-1]):
        problems.append(f"{path}: until_held is recorded before repetition {count}'s steps are closed")
    return problems


def run_problems(run: ProcedureRun, procedure: Procedure) -> list[str]:
    """What is wrong with each recorded step, nested ones included, read against the run's procedure."""
    return _recorded_problems(procedure, procedure.steps, run.recorded_steps, "")


def _pending_in(
    procedure: Procedure, steps: tuple[ProcedureStep, ...], recorded: RecordedSteps, prefix: str, inherited: tuple[str, ...]
) -> list[PendingStep]:
    """The open steps of one list, each after the steps it waits on; `inherited` names what the enclosing step waits on."""
    found = []
    for step in steps_in_order(steps):
        record = recorded.get(step.step_slug)
        if is_closed(procedure, step, record):
            continue
        waiting = inherited + tuple(_open_waits(procedure, step, steps, recorded, prefix))
        found += _pending_of(procedure, step, record, prefix + step.step_slug, waiting)
    return found


def _pending_of(
    procedure: Procedure, step: ProcedureStep, record: RecordedStep | None, path: str, waiting: tuple[str, ...]
) -> list[PendingStep]:
    """What an open step owes. A record that does not fit its step, or names no declared branch, owes as if not begun."""
    structure = step.structure
    if structure is None:
        return [PendingStep(path, waiting)]
    if isinstance(structure, Branches):
        if isinstance(record, BranchRecord) and record.branch in structure.steps_by_branch:
            return _pending_in(procedure, structure.steps_by_branch[record.branch], record.recorded_steps, f"{path}/{record.branch}/", ())
        return [PendingStep(path, waiting, OWES_BRANCH, tuple(structure.steps_by_branch))]
    if isinstance(structure, ForEach):
        if isinstance(record, ItemsRecord):
            inner = structure.steps
            return [found for item, steps in record.items.items() for found in _pending_in(procedure, inner, steps, f"{path}/{item}/", ())]
        return [PendingStep(path, waiting, OWES_ITEMS)]
    if not isinstance(record, RepeatRecord) or not record.repetitions:
        return _pending_in(procedure, structure.steps, {}, f"{path}/1/", waiting)
    count = len(record.repetitions)
    if not all_closed(procedure, structure.steps, record.repetitions[-1]):
        return _pending_in(procedure, structure.steps, record.repetitions[-1], f"{path}/{count}/", ())
    return [PendingStep(f"{path}/{count + 1}", (), OWES_REPETITION, until=structure.until)]


def pending_steps(run: ProcedureRun, procedure: Procedure) -> list[PendingStep]:
    """What the run still owes, each after the steps it waits on: every open step, nested ones by their path."""
    return _pending_in(procedure, procedure.steps, run.recorded_steps, "", ())


def runs_started_in(session_id: str, runs: list[ProcedureRun]) -> list[ProcedureRun]:
    return [run for run in runs if run.started_in_session_id == session_id]


def _appended_in(recorded: RecordedSteps, prefix: str) -> list[tuple[str, AppendedItem]]:
    """Each appended item in `recorded`, at any depth, with the path its steps are named under."""
    found: list[tuple[str, AppendedItem]] = []
    for step_slug, record in recorded.items():
        path = prefix + step_slug
        if isinstance(record, BranchRecord):
            found += _appended_in(record.recorded_steps, f"{path}/{record.branch}/")
        elif isinstance(record, RepeatRecord):
            for number, repetition in enumerate(record.repetitions, start=1):
                found += _appended_in(repetition, f"{path}/{number}/")
        elif isinstance(record, ItemsRecord):
            found += [(f"{path}/{item.item_slug}/", item) for item in record.appended]
            for item_slug, steps in record.items.items():
                found += _appended_in(steps, f"{path}/{item_slug}/")
    return found


def items_appended_in(run: ProcedureRun, session_id: str) -> list[str]:
    """The path prefix of each item a session appended to the run; that session owes those items' open steps too."""
    return [prefix for prefix, item in _appended_in(run.recorded_steps, "") if item.appended_in_session_id == session_id]


def run_times_not_in_utc(run: ProcedureRun) -> list[str]:
    """Each time the run holds that is not written in UTC, as the message lint reports."""
    found = [] if is_utc(run.started_at) else ["started_at"]
    found += [f"{prefix}appended_at" for prefix, item in _appended_in(run.recorded_steps, "") if not is_utc(item.appended_at)]
    return [not_in_utc_message(where) for where in found]


# Changing a run. A change is made at a step's path; the caller refuses it when it adds a problem `run_problems` finds,
# so these functions only find the step and refuse what no check on the run could describe.

type StepChange = Callable[[ProcedureStep, RecordedStep | None, str], RecordedStep]


def changed_steps(procedure: Procedure, recorded: RecordedSteps, step_path: str, change: StepChange) -> RecordedSteps:
    """The recorded steps with `change` made to the step at `step_path`. Recording inside the repetition after the
    last begins it."""
    return _changed(procedure, procedure.steps, recorded, step_path.split(PATH_SEPARATOR), change, "")


def _changed(
    procedure: Procedure, steps: tuple[ProcedureStep, ...], recorded: RecordedSteps, segments: list[str], change: StepChange, prefix: str
) -> RecordedSteps:
    step_slug, rest = segments[0], segments[1:]
    path = prefix + step_slug
    step = next((step for step in steps if step.step_slug == step_slug), None)
    if step is None:
        raise InvalidArgument(f"`{path}` is not a step of procedure `{procedure.procedure_slug}` there")
    current = recorded.get(step_slug)
    if not rest:
        return {**recorded, step_slug: change(step, current, path)}
    if step.structure is None:
        raise InvalidArgument(f"{path} has no steps inside it, so {prefix}{PATH_SEPARATOR.join(segments)} does not name a step")
    if len(rest) < 2:
        raise InvalidArgument(f"{prefix}{PATH_SEPARATOR.join(segments)} does not name a step: a path ends with a step's slug")
    if isinstance(current, StepRecord) and procedure.outcome_of(current.state) == SKIPPED:
        raise InvalidArgument(f"{path} is skipped whole; record it pending first to carry it out")
    instance, inner = rest[0], rest[1:]
    inner_prefix = f"{path}/{instance}/"
    structure = step.structure
    updated: RecordedStep
    if isinstance(structure, Branches):
        if not isinstance(current, BranchRecord):
            raise InvalidArgument(f"choose a branch of {path} first")
        if instance != current.branch or instance not in structure.steps_by_branch:
            raise InvalidArgument(f"{path} took branch `{current.branch}`, not `{instance}`")
        branch_steps = structure.steps_by_branch[instance]
        updated = replace(current, recorded_steps=_changed(procedure, branch_steps, current.recorded_steps, inner, change, inner_prefix))
    elif isinstance(structure, ForEach):
        if not isinstance(current, ItemsRecord):
            raise InvalidArgument(f"record the items of {path} first")
        if instance not in current.items:
            raise InvalidArgument(f"`{instance}` is not an item of {path}")
        updated = replace(
            current,
            items={**current.items, instance: _changed(procedure, structure.steps, current.items[instance], inner, change, inner_prefix)},
        )
    else:
        updated = _changed_repetition(procedure, structure, current, path, instance, inner, change)
    return {**recorded, step_slug: updated}


def _changed_repetition(
    procedure: Procedure, repeat: Repeat, current: RecordedStep | None, path: str, instance: str, inner: list[str], change: StepChange
) -> RepeatRecord:
    record = current if isinstance(current, RepeatRecord) else RepeatRecord(())
    count = len(record.repetitions)
    if not _REPETITION_NUMBER.match(instance):
        raise InvalidArgument(f"{path}/{instance} is not a repetition: repetitions are numbered from 1")
    number = int(instance)
    if number < count:
        raise InvalidArgument(f"{path}/{number} is finished; only the last repetition, {count}, is recorded in")
    if number > count + 1 or (number == count + 1 and record.until_held):
        raise InvalidArgument(f"{path} is at repetition {count}; record in it, or begin repetition {count + 1} unless its until held")
    repetitions = record.repetitions if number == count else (*record.repetitions, {})
    last = _changed(procedure, repeat.steps, repetitions[-1], inner, change, f"{path}/{number}/")
    return RepeatRecord((*repetitions[:-1], last), record.until_held)


def _is_skipped_whole(procedure: Procedure, record: RecordedStep | None) -> bool:
    return isinstance(record, StepRecord) and procedure.outcome_of(record.state) == SKIPPED


def state_change(state: str, reason: str | None) -> StepChange:
    def change(step: ProcedureStep, current: RecordedStep | None, path: str) -> RecordedStep:
        if step.structure is not None and not isinstance(current, StepRecord | None):
            raise InvalidArgument(f"{path} has begun: its steps are recorded, so it is closed by them")
        return StepRecord(state, reason)

    return change


def branch_choice(procedure: Procedure, branch: str) -> StepChange:
    def change(step: ProcedureStep, current: RecordedStep | None, path: str) -> RecordedStep:
        if not isinstance(step.structure, Branches):
            raise InvalidArgument(f"{path} does not branch")
        if branch not in step.structure.steps_by_branch:
            raise InvalidArgument(f"`{branch}` is not a branch of {path}; it has {', '.join(step.structure.steps_by_branch)}")
        if isinstance(current, BranchRecord) and current.recorded_steps:
            raise InvalidArgument(f"{path} took branch `{current.branch}` and has steps recorded in it")
        if _is_skipped_whole(procedure, current):
            raise InvalidArgument(f"{path} is skipped whole; record it pending first to carry it out")
        return BranchRecord(branch, {})

    return change


def item_list(procedure: Procedure, items: list[str]) -> StepChange:
    def change(step: ProcedureStep, current: RecordedStep | None, path: str) -> RecordedStep:
        if not isinstance(step.structure, ForEach):
            raise InvalidArgument(f"{path} does not run per item")
        if not all(map(_is_slug, items)) or len(set(items)) != len(items):
            raise InvalidArgument(f"{path}: items are distinct slugs")
        if isinstance(current, ItemsRecord) and any(current.items.values()):
            raise InvalidArgument(f"the items of {path} are begun: steps are recorded for them; append further items instead")
        if _is_skipped_whole(procedure, current):
            raise InvalidArgument(f"{path} is skipped whole; record it pending first to carry it out")
        return ItemsRecord({item: {} for item in items})

    return change


def items_appended(items: list[str], session_id: str, appended_at: datetime.datetime) -> StepChange:
    """Append items to a per-item step's recorded list, at any point in the run. Items already listed, and the steps
    recorded for them, stay as they are; each appended item is owed until its steps are closed."""

    def change(step: ProcedureStep, current: RecordedStep | None, path: str) -> RecordedStep:
        if not isinstance(step.structure, ForEach):
            raise InvalidArgument(f"{path} does not run per item")
        if not isinstance(current, ItemsRecord):
            raise InvalidArgument(f"record the items of {path} first")
        if not items or not all(map(_is_slug, items)) or len(set(items)) != len(items):
            raise InvalidArgument(f"{path}: appended items are one or more distinct slugs")
        listed = [item for item in items if item in current.items]
        if listed:
            raise InvalidArgument(f"{path} already lists {', '.join(listed)}")
        appended = tuple(AppendedItem(item, appended_at, session_id) for item in items)
        return ItemsRecord({**current.items, **{item: {} for item in items}}, current.appended + appended)

    return change


def until_holds(step: ProcedureStep, current: RecordedStep | None, path: str) -> RecordedStep:
    if not isinstance(step.structure, Repeat):
        raise InvalidArgument(f"{path} does not repeat")
    if step.structure.until is None:
        raise InvalidArgument(f"{path} declares no until; it ends after {step.structure.at_most} repetitions")
    if not isinstance(current, RepeatRecord):
        raise InvalidArgument(f"{path} has no repetition yet")
    return replace(current, until_held=True)
