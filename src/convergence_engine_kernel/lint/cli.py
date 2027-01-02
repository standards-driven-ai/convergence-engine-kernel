"""engine-lint: lint a convergence engine repository (or the kernel's own) against the kernel's document shapes."""

import argparse
import sys
from pathlib import Path

from convergence_engine_kernel.change_trailers.commit_checks import CommitRange, check_commits
from convergence_engine_kernel.change_trailers.pre_push import pushed_ranges
from convergence_engine_kernel.commit_timezone import commit_timezone_for, offset_mismatches, pending_commit_identities, refusal
from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.lint.config import merge_policy_in, read_config
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.runner import lint_every_scope
from convergence_engine_kernel.modules.loading import load_selected_modules
from convergence_engine_kernel.versions.index import default_branch_ref

COMMITS = "commits"
COMMIT_TIMEZONE = "commit-timezone"


def _report(findings: list[tuple[Finding, str]], strict: bool) -> int:
    failing = 0
    for finding, severity in findings:
        fails = severity == "blocking" or (strict and severity == "warning")
        failing += fails
        label = "FAIL" if fails else ("NOTE" if severity == "notice" else "WARN")
        print(f"{label} {finding.check_id} {finding.path}: {finding.message}")
    print(f"engine-lint: {len(findings)} finding(s), {failing} failing")
    return 1 if failing else 0


def _commits(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="engine-lint commits",
        description="Check a range of commits against the Changes they name: before a push, in CI, and for the steward.",
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--base", metavar="REF", help="the range's base: the branch merged into, or the tip before a push")
    source.add_argument(
        "--pre-push",
        action="store_true",
        help="read the refs a push sends from standard input, as git gives them to the pre-push hook",
    )
    parser.add_argument("--head", default="HEAD", metavar="REF", help="the range's tip (default: HEAD)")
    parser.add_argument(
        "--default-branch",
        action="store_true",
        help="the range landed on the default branch (a push to it): a commit carrying several Changes is a squash",
    )
    parser.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    arguments = parser.parse_args(argv)
    root = Path(arguments.root).resolve()
    try:
        modules = load_selected_modules(root)
        config = read_config(root, modules.kinds, modules.check_ids)
        policy, index_registries = merge_policy_in(root), frozenset(modules.kinds.index_registries)
        if arguments.pre_push:
            findings = [
                finding
                for pushed in pushed_ranges(sys.stdin.read().splitlines(), default_branch_ref(root, None))
                for finding in check_commits(root, pushed.commit_range, policy, index_registries)
                # a Change is signed after its branch is pushed for review; only a push to the default branch needs it
                if pushed.to_default_branch or finding.check_id != "CHANGE_REVIEWED"
            ]
        else:
            findings = check_commits(root, CommitRange(arguments.base, arguments.head, arguments.default_branch), policy, index_registries)
    except KernelError as error:
        print(f"engine-lint: {error}", file=sys.stderr)
        return 2
    return _report([(finding, config.severities[finding.check_id]) for finding in findings], arguments.strict)


def _commit_timezone(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="engine-lint commit-timezone",
        description="Refuse, from a commit hook, a commit whose author or committer date is not in the zone commits here are dated in.",
    )
    parser.add_argument("--root", default=".", help="the repository root (default: the current directory)")
    root = Path(parser.parse_args(argv).root).resolve()
    try:
        zone = commit_timezone_for(root)
        mismatches = offset_mismatches(pending_commit_identities(root), zone)
    except KernelError as error:
        print(f"engine-lint: {error}", file=sys.stderr)
        return 2
    if mismatches:
        print(f"engine-lint: {refusal(mismatches, zone)}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    given = sys.argv[1:] if argv is None else argv
    if given[:1] == [COMMITS]:
        return _commits(given[1:])
    if given[:1] == [COMMIT_TIMEZONE]:
        return _commit_timezone(given[1:])
    parser = argparse.ArgumentParser(
        prog="engine-lint",
        description=(
            "Lint a repository's documents, registries, engine identity and forbidden terms;"
            " `engine-lint commits --base REF` checks a range of commits; `engine-lint commit-timezone`, from a commit hook,"
            " the zone of the commit being made."
        ),
    )
    parser.add_argument("root", nargs="?", default=".", help="the repository root (default: the current directory)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures (a notice never fails)")
    parser.add_argument(
        "--since",
        default="HEAD",
        metavar="REV",
        help="check titles only in files that differ from this commit or are untracked (default: HEAD; a pull request passes its base)",
    )
    parser.add_argument("--all-titles", action="store_true", help="check the title of every document, changed or not")
    arguments = parser.parse_args(given)

    root = Path(arguments.root).resolve()
    try:
        findings = lint_every_scope(root, arguments.since, arguments.all_titles)
    except KernelError as error:
        print(f"engine-lint: {error}", file=sys.stderr)
        return 2

    return _report(findings, arguments.strict)


if __name__ == "__main__":
    sys.exit(main())
