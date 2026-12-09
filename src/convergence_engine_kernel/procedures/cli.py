"""engine-procedure: start a procedure run, record its steps, and list what a session's runs still owe."""

import argparse
import sys
from pathlib import Path

from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.procedures.operations import (
    OpenRun,
    UnreadableRun,
    append_items,
    choose_branch,
    open_runs,
    record_items,
    record_step,
    record_until_held,
    start_run,
)
from convergence_engine_kernel.procedures.runs import OWES_BRANCH, OWES_ITEMS, OWES_REPETITION, PendingStep
from convergence_engine_kernel.tool_commands import runnable


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="engine-procedure",
        description=(
            "Run a procedure: start a run, record each step's state, the branch a step takes, the items a step runs for "
            "(and items appended while it runs) "
            "and when a repeat's until holds, and list what a session's runs still owe. A step inside another is named by "
            "its path: route/approved/publish, review/2/read, publish-each/site/post."
        ),
    )
    parser.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    commands = parser.add_subparsers(dest="command", required=True)

    start = commands.add_parser("start", help="start a run of a procedure; prints the run's path")
    start.add_argument("procedure", help="the procedure's slug")
    start.add_argument("--session-id", required=True, help="the session starting the run; only it is held to finish the run")

    run_help = "the run's path, relative to the root (procedure-runs/….yaml), as start prints it"
    record = commands.add_parser("record", help="record one step's state in a run; recording in the next repetition begins it")
    record.add_argument("run", help=run_help)
    record.add_argument("step", help="the step's path")
    record.add_argument("state", help="a state the procedure declares, or pending")
    record.add_argument("--reason", default=None, help="for a skipped step: one of the procedure's skip reasons")

    choose = commands.add_parser("choose", help="record the branch a branching step takes")
    choose.add_argument("run", help=run_help)
    choose.add_argument("step", help="the branching step's path")
    choose.add_argument("branch", help="one of the step's branches")

    items = commands.add_parser("items", help="record the items a per-item step runs once for (none, if there are none)")
    items.add_argument("run", help=run_help)
    items.add_argument("step", help="the per-item step's path")
    items.add_argument("items", nargs="*", help="each item, by a slug")

    append = commands.add_parser(
        "append", help="append items to a per-item step's list while the run proceeds; the items already listed stay as they are"
    )
    append.add_argument("run", help=run_help)
    append.add_argument("step", help="the per-item step's path")
    append.add_argument("items", nargs="+", help="each item to append, by a slug")
    append.add_argument("--session-id", required=True, help="the session appending the items; it owes their steps too")

    until = commands.add_parser("until", help="record that a repeating step's until holds after its last repetition")
    until.add_argument("run", help=run_help)
    until.add_argument("step", help="the repeating step's path")

    owed = commands.add_parser("open", help="list the pending steps of the runs a session started; exits 1 when any are open")
    owed.add_argument("--session-id", required=True, help="the session whose runs to list")
    return parser


def unreadable_run_problems(unreadable_run: UnreadableRun, located: str | None = None) -> str:
    """What is wrong with a run file that cannot be read; `located` names it when it is not under the current root."""
    return f"{located or unreadable_run.path} cannot be read, so it is owed by every session: {'; '.join(unreadable_run.problems)}"


def unreadable_run_repair(run_path: str, root: str = ".") -> str:
    """How to repair a run file that cannot be read; `root` is its repository as the session reaches it: `.` from
    inside, or its path from another worktree."""
    history = f"git log -p -- {run_path}" if root == "." else f"git -C {root} log -p -- {run_path}"
    return (
        f"Repair it until `{runnable(f'engine-lint {root}')}` reports nothing for it (`{history}` shows its committed "
        "states), then record again any step it lost"
    )


def describe(open_run: OpenRun | UnreadableRun) -> str:
    if isinstance(open_run, UnreadableRun):
        return f"{unreadable_run_problems(open_run)}. {unreadable_run_repair(open_run.path)}"
    if open_run.unresolved is not None:
        return f"{open_run.run.path}: {open_run.unresolved}"
    return f"{open_run.run.path} ({open_run.run.procedure_slug}): pending {', '.join(map(describe_pending, open_run.pending))}"


def describe_pending(step: PendingStep) -> str:
    """A pending step, what it waits on, and what it owes when that is not a state."""
    waits = f" (waits on {', '.join(step.waiting_on)})" if step.waiting_on else ""
    if step.owes == OWES_BRANCH:
        return f"{step.step_path}{waits} (choose {' or '.join(step.choices)})"
    if step.owes == OWES_ITEMS:
        return f"{step.step_path}{waits} (record its items)"
    if step.owes == OWES_REPETITION:
        ending = f", or record that its until holds: {step.until}" if step.until is not None else ""
        return f"{step.step_path}{waits} (begin it{ending})"
    return f"{step.step_path}{waits}"


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    root = Path(arguments.root).resolve()
    try:
        if not root.is_dir():
            raise InvalidArgument(f"--root {root} is not a directory")
        if arguments.command == "start":
            print(start_run(root, arguments.procedure, arguments.session_id).relative_to(root))
        elif arguments.command == "record":
            record_step(root, arguments.run, arguments.step, arguments.state, arguments.reason)
        elif arguments.command == "choose":
            choose_branch(root, arguments.run, arguments.step, arguments.branch)
        elif arguments.command == "items":
            record_items(root, arguments.run, arguments.step, arguments.items)
        elif arguments.command == "append":
            append_items(root, arguments.run, arguments.step, arguments.items, arguments.session_id)
        elif arguments.command == "until":
            record_until_held(root, arguments.run, arguments.step)
        else:
            found = open_runs(root, arguments.session_id)
            for open_run in found:
                print(describe(open_run))
            return 1 if found else 0
    except KernelError as error:
        print(f"engine-procedure: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
