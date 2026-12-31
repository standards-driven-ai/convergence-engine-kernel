"""The conditions the guard asks: the kernel's own, and those a repository declares in `.engine-stop-guard.yaml`.

A condition is a function `(root, session_id) -> obligations`. It reads local files only, with no network and no
model call, so the guard stays quick and gives the same answer twice. The kernel's one condition, `procedure-runs`,
holds a session to the pending steps of the procedure runs it started, and to every run file that cannot be read, in
this checkout and in every worktree of its repository (`decision:2026-12-02-a-procedure-declares-steps-and-a-run-records-them`).
"""

import importlib
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from convergence_engine_kernel.document_kinds import SLUG_PATTERN
from convergence_engine_kernel.errors import MalformedDocument
from convergence_engine_kernel.procedures.cli import unreadable_run_problems, unreadable_run_repair
from convergence_engine_kernel.procedures.definitions import DONE, SKIPPED
from convergence_engine_kernel.procedures.operations import OpenRun, UnreadableRun, open_runs
from convergence_engine_kernel.procedures.runs import OWES_BRANCH, OWES_ITEMS, OWES_REPETITION, PATH_SEPARATOR
from convergence_engine_kernel.review.git import git
from convergence_engine_kernel.stop_guard.obligations import ConditionOutcome, Obligation
from convergence_engine_kernel.tool_commands import runnable
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

CONFIG_FILE = ".engine-stop-guard.yaml"
CONFIGURATION_SLUG = "configuration"  # where a malformed CONFIG_FILE is reported
PROCEDURE_RUNS_SLUG = "procedure-runs"
_CONFIG_KEYS = ("conditions",)
_CONDITION_KEYS = ("condition_slug", "callable")
_CALLABLE_PATH = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*:[A-Za-z_][A-Za-z0-9_]*$")

Condition = Callable[[Path, str], Sequence[Obligation]]


@dataclass(frozen=True)
class ConditionDeclaration:
    condition_slug: str
    callable_path: str  # `package.module:function`


def worktree_roots(root: Path) -> list[Path]:
    """`root`, then every other worktree of its repository: a session may start a run in any of them."""
    if not (root / ".git").exists():
        return [root]
    listed = git(root, "worktree", "list", "--porcelain")
    trees = [Path(line.removeprefix("worktree ")) for line in listed.splitlines() if line.startswith("worktree ")]
    resolved_root = root.resolve()
    others = [tree for tree in trees if tree.is_dir() and tree.resolve() != resolved_root]
    return [root, *others]


def _choices(values: Sequence[str]) -> str:
    return "|".join(sorted(values))


def unreadable_run_obligation(root: Path, tree: Path, unreadable_run: UnreadableRun) -> Obligation:
    """A run file that cannot be read, owed by every session since whose it is cannot be known. Pure."""
    located = unreadable_run.path if tree == root else f"{tree}/{unreadable_run.path}"
    return Obligation(
        obligation_key=f"{located}#unreadable",
        summary=unreadable_run_problems(unreadable_run, located),
        next_action=unreadable_run_repair(unreadable_run.path, "." if tree == root else str(tree)),
        actionable=True,
        owed_by_every_session=True,
    )


def run_obligations(root: Path, tree: Path, open_run: OpenRun | UnreadableRun) -> list[Obligation]:
    """One obligation per pending step of a run, or one for a run whose procedure no longer resolves, or one for a run
    file that cannot be read. Pure."""
    if isinstance(open_run, UnreadableRun):
        return [unreadable_run_obligation(root, tree, open_run)]
    run = open_run.run
    located = run.path if tree == root else f"{tree}/{run.path}"
    command = runnable("engine-procedure" if tree == root else f"engine-procedure --root {tree}")
    lint = runnable("engine-lint ." if tree == root else f"engine-lint {tree}")
    if open_run.procedure is None:
        return [
            Obligation(
                obligation_key=f"{located}#unresolved",
                summary=f"{located}: {open_run.unresolved}",
                next_action=f"make the procedure resolve again (`{lint}` names what is wrong), then record each pending step",
                actionable=True,
            )
        ]
    states = open_run.procedure.step_states
    done = _choices([state for state, outcome in states.items() if outcome == DONE])
    skipped = _choices([state for state, outcome in states.items() if outcome == SKIPPED])
    reasons = _choices(list(open_run.procedure.skip_reasons))
    obligations = []
    for step in open_run.pending:
        waits = f"; waits on {', '.join(step.waiting_on)}" if step.waiting_on else ""
        path = step.step_path
        if step.owes == OWES_BRANCH:
            owed, action = "owes the branch it takes", f"`{command} choose {run.path} {path} <{_choices(step.choices)}>`"
        elif step.owes == OWES_ITEMS:
            owed, action = "owes its items", f"`{command} items {run.path} {path} [<item> …]`"
        elif step.owes == OWES_REPETITION:
            repeating_step = path.rpartition(PATH_SEPARATOR)[0]
            owed = "owes its next repetition"
            action = f"begin it by recording a step inside it (`{command} record {run.path} {path}/<step> …`)"
            if step.until is not None:
                condition = step.until[:1].lower() + step.until[1:]
                action += f", or, if {condition} holds, `{command} until {run.path} {repeating_step}`"
        else:
            owed = "is pending"
            action = (
                f"`{command} record {run.path} {path} <{done}>` once carried out, or "
                f"`{command} record {run.path} {path} <{skipped}> --reason <{reasons}>`"
            )
        obligations.append(
            Obligation(
                obligation_key=f"{located}#{path}",
                summary=f"{located} ({run.procedure_slug}): step `{path}` {owed}{waits}",
                next_action=action,
                actionable=not step.waiting_on,
            )
        )
    return obligations


def open_procedure_steps(root: Path, session_id: str) -> list[Obligation]:
    """The kernel's condition: the pending steps of every procedure run this session started, and every run file that
    cannot be read."""
    return [
        obligation
        for tree in worktree_roots(root)
        for open_run in open_runs(tree, session_id)
        for obligation in run_obligations(root, tree, open_run)
    ]


KERNEL_CONDITIONS: dict[str, Condition] = {PROCEDURE_RUNS_SLUG: open_procedure_steps}


def declarations_from(raw: Any) -> list[ConditionDeclaration]:
    """The conditions a configuration declares, validated. Pure."""
    if raw is None:
        return []
    if not isinstance(raw, dict) or set(raw) - set(_CONFIG_KEYS):
        raise MalformedDocument(f"{CONFIG_FILE} is a mapping holding only {', '.join(_CONFIG_KEYS)}")
    entries = raw.get("conditions", [])
    if not isinstance(entries, list):
        raise MalformedDocument(f"{CONFIG_FILE}: conditions lists {', '.join(_CONDITION_KEYS)} pairs")
    declarations: list[ConditionDeclaration] = []
    for position, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or set(entry) != set(_CONDITION_KEYS):
            raise MalformedDocument(f"{CONFIG_FILE}: condition {position} holds exactly {', '.join(_CONDITION_KEYS)}")
        slug, path = entry["condition_slug"], entry["callable"]
        if not isinstance(slug, str) or not SLUG_PATTERN.match(slug):
            raise MalformedDocument(f"{CONFIG_FILE}: condition {position}: condition_slug is a slug")
        if slug in KERNEL_CONDITIONS or slug == CONFIGURATION_SLUG or any(d.condition_slug == slug for d in declarations):
            raise MalformedDocument(f"{CONFIG_FILE}: condition_slug `{slug}` is already taken")
        if not isinstance(path, str) or not _CALLABLE_PATH.match(path):
            raise MalformedDocument(f"{CONFIG_FILE}: condition `{slug}`: callable is `package.module:function`")
        declarations.append(ConditionDeclaration(slug, path))
    return declarations


def read_declarations(root: Path) -> list[ConditionDeclaration]:
    path = root / CONFIG_FILE
    if not path.is_file():
        return []
    try:
        raw = load_yaml(path.read_text(encoding="utf-8"))
    except YAMLError as error:
        raise MalformedDocument(f"{CONFIG_FILE} does not parse: {str(error).splitlines()[0]}") from error
    return declarations_from(raw)


def import_condition(declaration: ConditionDeclaration) -> Condition:
    module_name, function_name = declaration.callable_path.split(":")
    function: Condition = getattr(importlib.import_module(module_name), function_name)
    if not callable(function):
        raise TypeError(f"{declaration.callable_path} is not callable")
    return function


def ask(condition_slug: str, condition: Condition, root: Path, session_id: str) -> ConditionOutcome:
    """One condition's answer; a condition that raises, or answers with anything but obligations, reports an error."""
    try:
        answer = condition(root, session_id)
        obligations = tuple(answer)
        if not all(isinstance(obligation, Obligation) for obligation in obligations):
            raise TypeError("a condition returns Obligation values")
    except Exception as error:  # a broken condition must never trap a session; the guard reports it instead
        return ConditionOutcome(condition_slug, (), f"{type(error).__name__}: {error}")
    return ConditionOutcome(condition_slug, obligations)


def ask_every_condition(root: Path, session_id: str) -> list[ConditionOutcome]:
    """The kernel's conditions, then the repository's, in declared order; a configuration that cannot be read is
    reported as an error of its own, and the kernel's conditions are still asked."""
    outcomes = [ask(slug, condition, root, session_id) for slug, condition in KERNEL_CONDITIONS.items()]
    try:
        declarations = read_declarations(root)
    except MalformedDocument as error:
        return [*outcomes, ConditionOutcome(CONFIGURATION_SLUG, (), str(error))]
    for declaration in declarations:
        try:
            condition = import_condition(declaration)
        except Exception as error:  # an engine's condition that cannot load is reported, never fatal
            outcomes.append(ConditionOutcome(declaration.condition_slug, (), f"cannot load {declaration.callable_path}: {error}"))
            continue
        outcomes.append(ask(declaration.condition_slug, condition, root, session_id))
    return outcomes
