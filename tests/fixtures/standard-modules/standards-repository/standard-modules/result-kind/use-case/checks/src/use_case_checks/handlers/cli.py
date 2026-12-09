"""Entry shell: `use-case-check FILE...` prints each finding and exits 0 (none), 1 (findings) or 2 (unreadable)."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from use_case_checks.domain.errors import UseCaseUnreadableError
from use_case_checks.services.check_use_case import check_use_case_file

PASSED = 0
FINDINGS = 1
UNREADABLE = 2


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="use-case-check", description="Run the use-case definition's rule-based checks.")
    parser.add_argument("files", nargs="+", type=Path, help="use-case files to check")
    arguments = parser.parse_args(argv)
    status = PASSED
    for path in arguments.files:
        try:
            findings = check_use_case_file(path)
        except UseCaseUnreadableError as error:
            print(f"{path}: cannot be read as a use case: {error}", file=sys.stderr)
            status = UNREADABLE
            continue
        for finding in findings:
            print(f"{path}: {finding.check} {finding.at}: {finding.reason}")
        if findings and status == PASSED:
            status = FINDINGS
    return status
