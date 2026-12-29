"""engine-scaffold: create a new convergence engine repository from the kernel."""

import argparse
import sys
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.clock import today as utc_today
from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.scaffold.create import create_engine_repository, lock_environment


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
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        written = create_engine_repository(
            into=Path(arguments.into).resolve(),
            engine_slug=arguments.engine_slug,
            engine_name=arguments.engine_name,
            engine_purpose=arguments.engine_purpose,
            kernel_rev=arguments.kernel_rev,
            replace={PurePosixPath(path) for path in arguments.replace},
            today=utc_today(),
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
