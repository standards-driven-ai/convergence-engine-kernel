"""engine-harness: install what each agent harness needs in this repository."""

import argparse
import os
import sys
from pathlib import Path

from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.harness.install import UNCHANGED, install, read_grade_models
from convergence_engine_kernel.harness.installations import HARNESSES, detected_harnesses, require_harnesses
from convergence_engine_kernel.harness.model_grades import DEFAULT_DISCIPLINE
from convergence_engine_kernel.harness.renderers import Gap


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine-harness", description="Install what each agent harness needs in this repository.")
    parser.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    commands = parser.add_subparsers(dest="command", required=True)
    install_command = commands.add_parser(
        "install",
        help="install a harness's hooks, plugin, agents and skills; idempotent, so it also installs what a newer kernel adds",
    )
    install_command.add_argument(
        "--harness",
        action="append",
        choices=HARNESSES,
        help="a harness to install for (repeatable); default: the harness whose shell runs this command",
    )
    install_command.add_argument("--quiet", action="store_true", help="print nothing unless something fails")
    models_command = commands.add_parser(
        "models",
        help="print each capability grade's models (the first is the default; the lead may choose any), the grade that is "
        "standard, and any fallback, for a run to record",
    )
    models_command.add_argument(
        "--harness",
        action="append",
        choices=HARNESSES,
        help="a harness to resolve for (repeatable); default: the harness whose shell runs this command",
    )
    models_command.add_argument(
        "--discipline",
        default=DEFAULT_DISCIPLINE,
        help=f"the discipline whose pins and standard grade apply (default: {DEFAULT_DISCIPLINE})",
    )
    return parser


def _print_models(root: Path, harnesses: list[str], discipline: str) -> None:
    grade_models = read_grade_models(root)
    for harness in harnesses:
        for resolved in grade_models.resolve_every_grade(harness, discipline):
            print(resolved.describe())


def gap_lines(gaps: list[Gap]) -> list[str]:
    """One line per field a harness cannot carry, naming every definition that sets it."""
    by_field: dict[tuple[str, str, str], list[str]] = {}
    for gap in gaps:
        by_field.setdefault((gap.harness, gap.field, gap.note), []).append(gap.definition)
    return [
        f"{harness}: not carried: {field}, set by {', '.join(definitions)}. {note}"
        for (harness, field, note), definitions in by_field.items()
    ]


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    root = Path(arguments.root).resolve()
    try:
        if not root.is_dir():
            raise InvalidArgument(f"--root {root} is not a directory")
        harnesses = require_harnesses(arguments.harness or detected_harnesses(os.environ))
        if not harnesses:
            if not getattr(arguments, "quiet", False):
                print(f"engine-harness: no harness runs this shell; name one with --harness ({', '.join(HARNESSES)})")
            return 0
        if arguments.command == "models":
            _print_models(root, harnesses, arguments.discipline)
            return 0
        installation = install(root, harnesses)
        for installed in installation.installed:
            if not arguments.quiet or installed.outcome != UNCHANGED:
                print(f"{installed.harness}: {installed.outcome} {installed.path}", file=sys.stderr if arguments.quiet else sys.stdout)
        if not arguments.quiet:
            for line in gap_lines(installation.gaps):
                print(line, file=sys.stderr)
            for resolved in installation.fallbacks:
                print(f"capability grade {resolved.describe()}", file=sys.stderr)
    except KernelError as error:
        print(f"engine-harness: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
