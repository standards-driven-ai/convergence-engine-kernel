"""engine-scaffold: create a new convergence engine repository from the kernel; move an engine's kernel pin and refresh the
files the scaffold wrote, rewriting only those the engine left unchanged (scaffold/refresh.py)."""

import argparse
import datetime
import sys
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.identity import MINTER_OF_CLASS, IdentityClass
from convergence_engine_kernel.scaffold.create import (
    create_engine_repository,
    lock_environment,
    read_engine_repository_templates,
    read_record_templates,
    workspace_only_templates,
)
from convergence_engine_kernel.scaffold.plan import KERNEL_GIT_URL, exclude_newer_for
from convergence_engine_kernel.scaffold.refresh import UNRESOLVED_EXIT, RefreshAction, moved_pin, refresh_scaffold


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine-scaffold", description="Create convergence engine repositories from the kernel.")
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser(
        "create",
        help="write a new engine's repository files into a directory, mint its identity and lock its environment",
    )
    create.add_argument("--into", required=True, help="the new engine's repository root (it must exist)")
    create.add_argument("--engine-slug", required=True, help="the engine's handle, e.g. software-design")
    create.add_argument("--engine-name", required=True, help="the engine's readable name, e.g. Software Design")
    create.add_argument("--engine-purpose", required=True, help="the engine's discipline in one sentence")
    create.add_argument("--kernel-rev", required=True, help="the full commit hash of the kernel the engine pins")
    create.add_argument(
        "--replace", action="append", default=[], metavar="PATH", help="an existing file the scaffold may overwrite (repeatable)"
    )
    create.add_argument("--no-lock", action="store_true", help="skip `uv lock` (the lockfile must then be made before committing)")
    move = commands.add_parser("move-pin", help="pin the engine's kernel at another commit and relock; prints the commit it was pinned at")
    move.add_argument("--kernel-rev", required=True, help="the full commit hash of the kernel to pin")
    move.add_argument("--root", default=".", help="the engine's repository root (default: the current directory)")
    move.add_argument("--no-lock", action="store_true", help="skip `uv lock` (the lockfile must then be made before committing)")
    refresh = commands.add_parser(
        "refresh",
        help="after move-pin, in the new kernel's environment: rewrite each scaffold file the engine left as the old kernel wrote it, "
        "and list each one with no clear path forward",
    )
    refresh.add_argument("--from-kernel-rev", required=True, help="the kernel commit pinned before the move (move-pin prints it)")
    refresh.add_argument("--kernel-source", default=KERNEL_GIT_URL, help="where to fetch that commit from (default: the kernel's URL)")
    refresh.add_argument("--root", default=".", help="the engine's repository root (default: the current directory)")
    refresh.add_argument("--check", action="store_true", help="change nothing; list what a refresh would do")
    return parser


def _move_pin(arguments: argparse.Namespace) -> int:
    root = Path(arguments.root).resolve()
    pyproject = root / "pyproject.toml"
    moved, old_rev = moved_pin(pyproject.read_text(encoding="utf-8"), arguments.kernel_rev)
    pyproject.write_text(moved, encoding="utf-8")
    if not arguments.no_lock:
        lock_environment(root)
    print(f"from\t{old_rev}")
    return 0


def _refresh(arguments: argparse.Namespace) -> int:
    steps, proposals = refresh_scaffold(
        root=Path(arguments.root).resolve(),
        old_rev=arguments.from_kernel_rev,
        source=arguments.kernel_source,
        new_repository_templates=read_engine_repository_templates(),
        new_record_templates=read_record_templates(),
        skipped_record_templates=workspace_only_templates(),
        fallback_exclude_newer=exclude_newer_for(datetime.date.today()),
        check=arguments.check,
        mint=MINTER_OF_CLASS[IdentityClass.STANDING],
    )
    proposed = {proposal.path: proposal for proposal in proposals}
    for step in steps:
        line = [step.action.value, str(step.path), step.reason]
        if step.path in proposed:
            merge = proposed[step.path]
            line.append(
                f"proposal {merge.proposal} ({merge.conflicts} conflict(s))" if merge.conflicts else f"proposal {merge.proposal} (clean)"
            )
        print("\t".join(part for part in line if part))
    unresolved = sum(step.action is RefreshAction.UNRESOLVED for step in steps)
    if unresolved:
        print(
            f"engine-scaffold: {unresolved} file(s) with no clear path forward; the pin move is not done "
            "(guideline:shapes-and-migrations § Moving the Kernel Pin)",
            file=sys.stderr,
        )
        return UNRESOLVED_EXIT
    return 1 if arguments.check and steps else 0


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        if arguments.command == "move-pin":
            return _move_pin(arguments)
        if arguments.command == "refresh":
            return _refresh(arguments)
        written = create_engine_repository(
            into=Path(arguments.into).resolve(),
            engine_slug=arguments.engine_slug,
            engine_name=arguments.engine_name,
            engine_purpose=arguments.engine_purpose,
            kernel_rev=arguments.kernel_rev,
            replace={PurePosixPath(path) for path in arguments.replace},
            today=datetime.date.today(),
            lock=None if arguments.no_lock else lock_environment,
        )
    except KernelError as error:
        print(f"engine-scaffold: {error}", file=sys.stderr)
        return 2
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
