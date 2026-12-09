"""engine-lint: lint a convergence engine repository (or the kernel's own) against the kernel's record shapes."""

import argparse
import sys
from pathlib import Path

from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.lint.runner import lint_every_scope


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="engine-lint",
        description="Lint a repository's records, registries, engine identity and forbidden terms.",
    )
    parser.add_argument("root", nargs="?", default=".", help="the repository root (default: the current directory)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures (a notice never fails)")
    parser.add_argument(
        "--since",
        default="HEAD",
        metavar="REV",
        help="check titles only in files that differ from this commit or are untracked (default: HEAD; a pull request passes its base)",
    )
    parser.add_argument("--all-titles", action="store_true", help="check the title of every record, changed or not")
    arguments = parser.parse_args(argv)

    root = Path(arguments.root).resolve()
    try:
        findings = lint_every_scope(root, arguments.since, arguments.all_titles)
    except KernelError as error:
        print(f"engine-lint: {error}", file=sys.stderr)
        return 2

    failing = 0
    for finding, severity in findings:
        fails = severity == "blocking" or (arguments.strict and severity == "warning")
        failing += fails
        label = "FAIL" if fails else ("NOTE" if severity == "notice" else "WARN")
        print(f"{label} {finding.check_id} {finding.path}: {finding.message}")
    print(f"engine-lint: {len(findings)} finding(s), {failing} failing")
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
