"""engine-versions: a record's versions, worked out from history and never written.

Every command but `prepare`, `check-changes` and `diff --base` first brings the local index up to date with the default
branch's first-parent line. Exit codes: 0 answered and nothing wrong; 1 something to act on (an out-of-date or invalid
citation, a disagreement, a Change that touched no such record); 2 git could not answer (the message says why and what
to run).
"""

import argparse
import datetime
import sys
from collections.abc import Callable
from pathlib import Path

from convergence_engine_kernel.errors import KernelError
from convergence_engine_kernel.lint.config import CONFIG_FILE
from convergence_engine_kernel.versions import history, numbering, parts, queries, text_diffs
from convergence_engine_kernel.versions.change_records import front_matter_fields
from convergence_engine_kernel.versions.citations import citations_of
from convergence_engine_kernel.versions.index import VersionIndex, pull_request_index, refresh
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

EXIT_ACT = 1
EXIT_UNAVAILABLE = 2


def prepare(root: Path) -> None:
    """Turn on git's commit-graph with changed-path filters in this clone, and keep it written on every fetch."""
    history.set_config(root, "core.commitGraph", "true")
    history.set_config(root, "fetch.writeCommitGraph", "true")
    history.write_commit_graph(root)


def _index_registries(root: Path) -> frozenset[str]:
    """The index registries named in the lint configuration: their rows follow the records they list."""
    path = root / CONFIG_FILE
    try:
        raw = load_yaml(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except YAMLError:
        return frozenset()
    registries = raw.get("index_registries", {}) if isinstance(raw, dict) else {}
    return frozenset(registries) if isinstance(registries, dict) else frozenset()


def _print_agreement(problems: list[queries.AgreementProblem]) -> int:
    for problem in problems:
        print(f"{problem.change_uuid or '-'}: {problem.message}")
    print(f"engine-versions: {len(problems)} disagreement(s) between Changes and their commits")
    return EXIT_ACT if problems else 0


def _stale(root: Path, index: VersionIndex, paths: list[str]) -> int:
    acting = 0
    for relative in paths:
        fields = front_matter_fields((root / relative).read_text(encoding="utf-8"))
        for state in (queries.citation_state(index, root, citation) for citation in citations_of(fields or {})):
            numbers = "" if state.cited_number is None else f" (cited {state.cited_number}, now {state.current_number})"
            print(f"{state.status} {relative} {state.citation.field}: {state.citation.record_title}{numbers}: {state.detail}")
            acting += state.status in ("out-of-date", "invalid")
    return EXIT_ACT if acting else 0


def _run(arguments: argparse.Namespace, root: Path) -> int:
    command = arguments.command
    if command == "prepare":
        prepare(root)
        print("engine-versions: the commit-graph with changed-path filters is on in this clone")
        return 0
    if command == "check-changes":
        pull_request = pull_request_index(root, arguments.base, arguments.head)
        return _print_agreement(queries.agreement_problems(pull_request, _index_registries(root)))
    if command == "diff" and arguments.base:
        return _diff(root, pull_request_index(root, arguments.base, "HEAD"), arguments.record_uuid, arguments.change)
    index = refresh(root, arguments.branch, rebuild=command == "refresh" and arguments.rebuild)
    answers: dict[str, Callable[[], int]] = {
        "refresh": lambda: _say(f"engine-versions: {index.branch_ref} indexed to {index.tip} ({index.tip_seq} commits)"),
        "number": lambda: _number(root, index, arguments.record_uuid, arguments.at),
        "list": lambda: _list(index, arguments.record_uuid),
        "parts": lambda: _parts(root, index, arguments.record_uuid),
        "diff": lambda: _diff(root, index, arguments.record_uuid, arguments.change),
        "stale": lambda: _stale(root, index, arguments.paths),
        "at-date": lambda: _at_date(index, arguments.moment),
        "agreement": lambda: _print_agreement(queries.agreement_problems(index, _index_registries(root))),
        "cite": lambda: _say(_version_to_cite(root, index, arguments.record_uuid, arguments.change)),
        "number-citations": lambda: _number_citations(root, index, arguments.paths, arguments.check),
    }
    return answers[command]()


def _tracked_markdown(root: Path) -> list[str]:
    return history.tracked_paths(root, "*.md")


def _version_to_cite(root: Path, index: VersionIndex, record_uuid: str, change_uuid: str | None) -> str:
    change_paths = history.tracked_paths(root, "changes")
    open_changes = numbering.open_change_coverage(root, change_paths, index)
    migrating = numbering.open_change_migrations(root, change_paths, index)
    return numbering.version_to_cite(index, record_uuid, open_changes, change_uuid, migrating)


def _number_citations(root: Path, index: VersionIndex, paths: list[str], check: bool) -> int:
    found = numbering.number_citations(root, paths or _tracked_markdown(root), numbering.merged_number(index), write=not check)
    for relative, count in found.items():
        print(f"{'would number' if check else 'numbered'} {count} pending version(s) in {relative}")
    if check:
        return EXIT_ACT if found else 0
    total = sum(found.values())
    print(f"engine-versions: {total} pending version(s) numbered in {len(found)} file(s); a Change covers each as migrated")
    return 0


def _say(line: str) -> int:
    print(line)
    return 0


def _number(root: Path, index: VersionIndex, record_uuid: str, at: str | None) -> int:
    print(queries.record_number(index, record_uuid, None if at is None else queries.line_position(index, root, at)))
    return 0


def _list(index: VersionIndex, record_uuid: str) -> int:
    """Each version: its number, whether it altered the record's meaning, its commit and day, and the Changes that made it."""
    for state in queries.record_states(index, record_uuid):
        changes = " ".join(f"{change_uuid}:{effect}" for change_uuid, effect in state.changes) or "before-changes"
        print(f"v{state.number} {state.meaning} {state.commit_id} {state.committed_on.isoformat()} {changes}")
    return 0


def _parts(root: Path, index: VersionIndex, record_uuid: str) -> int:
    """Each version, and the part of the record each of its Changes made: from its commits, or what it stored before a squash."""
    for version in parts.version_parts(index, root, record_uuid):
        print(f"v{version.number} {version.meaning} {version.commit_id}")
        for part in version.parts:
            print(f"  {part.change_uuid} {part.effect}: {'; '.join(part.sections) or 'no part of its own'} ({part.read_from})")
    return 0


def _diff(root: Path, index: VersionIndex, record_uuid: str, change: str) -> int:
    """What a Change's commits did to a record, a migration's included: each commit's diff of the record's file."""
    found = queries.change_touches(index, record_uuid, change)
    if isinstance(found, queries.NoChangeTouches):
        print(f"engine-versions: {found.detail}", file=sys.stderr)
        return EXIT_ACT
    specs = [(f"{touch.commit_id}^:{touch.path}", f"{touch.commit_id}:{touch.path}") for touch in found.touches]
    texts = history.read_blobs(root, [spec for pair in specs for spec in pair])
    print(f"{found.change_uuid} {found.effect or 'undeclared'} {record_uuid}: {len(found.touches)} commit(s)")
    for touch, (before, after) in zip(found.touches, specs, strict=True):
        print(text_diffs.commit_diff(touch.path, touch.commit_id, texts.get(before), texts.get(after)), end="")
    return 0


def _at_date(index: VersionIndex, moment_text: str) -> int:
    moment = datetime.datetime.fromisoformat(moment_text)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=datetime.UTC)
    commit = queries.commit_at(index, moment)
    if commit is None:
        print(f"engine-versions: {index.branch_ref} has no commit by {moment_text}", file=sys.stderr)
        return EXIT_ACT
    print(commit)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine-versions", description="A record's versions, worked out from history.")
    parser.add_argument("--root", default=".", help="a path inside the repository (default: the current directory)")
    parser.add_argument("--branch", help="the default branch's ref (default: the fetched origin/HEAD, else main)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("prepare", help="turn on the commit-graph with changed-path filters in this clone (session start)")
    commands.add_parser("refresh", help="bring the index up to date").add_argument(
        "--rebuild", action="store_true", help="rebuild it from history"
    )
    number = commands.add_parser("number", help="a record's number, for display")
    number.add_argument("record_uuid")
    number.add_argument("--at", help="a commit on the default branch's first-parent line (default: its tip)")
    listing = commands.add_parser("list", help="every version of a record, whether it altered its meaning, and the Changes that made it")
    listing.add_argument("record_uuid")
    commands.add_parser("parts", help="which Change made which part of each version of a record, a squash's included").add_argument(
        "record_uuid"
    )
    diff = commands.add_parser("diff", help="what a Change's commits did to a record, a migration's included")
    diff.add_argument("record_uuid")
    diff.add_argument("change", help="the Change's UUID, or its end (six characters at least)")
    diff.add_argument("--base", help="read an unmerged pull request's range from this base to HEAD instead of the default branch")
    commands.add_parser("stale", help="the out-of-date citations of results").add_argument("paths", nargs="+")
    commands.add_parser("at-date", help="the default branch at a moment (ISO 8601; UTC when no offset)").add_argument("moment")
    commands.add_parser("agreement", help="where Changes on the default branch and their commits disagree")
    cite = commands.add_parser("cite", help="the version to write when citing a record now: v{n}, or v{n}+{tag} for an open Change's")
    cite.add_argument("record_uuid")
    cite.add_argument("--change", help="the open Change whose version to cite, where several here cover the record")
    numbers = commands.add_parser("number-citations", help="write v{n} for each pending version whose Change has merged")
    numbers.add_argument("paths", nargs="*", help="Markdown files (default: every tracked one)")
    numbers.add_argument("--check", action="store_true", help="write nothing; exit 1 when a pending version could be numbered")
    check = commands.add_parser("check-changes", help="a pull request's check: its Changes' declared records against its commits")
    check.add_argument("--base", required=True)
    check.add_argument("--head", default="HEAD")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    root = Path(arguments.root).resolve()
    try:
        return _run(arguments, root)
    except KernelError as error:
        print(f"engine-versions: {error}", file=sys.stderr)
        return EXIT_UNAVAILABLE


if __name__ == "__main__":
    sys.exit(main())
