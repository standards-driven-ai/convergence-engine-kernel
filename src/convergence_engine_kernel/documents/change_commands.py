"""engine-document's commands for Changes and their commits: the hook, the repair, the worktree's selection, and the paths
stored where squash merging is allowed (guideline:changes-and-commits)."""

import argparse
import sys
from pathlib import Path

from convergence_engine_kernel.change_trailers.assumption_trailers import add_assumption_trailers
from convergence_engine_kernel.change_trailers.branch_changes import ChangeRecord, merged_change_uuids
from convergence_engine_kernel.change_trailers.changed_paths import write_changed_paths
from convergence_engine_kernel.change_trailers.hook import add_change_trailer
from convergence_engine_kernel.change_trailers.repair import add_missing_change_trailers
from convergence_engine_kernel.change_trailers.selection import clear_selected_change, select_change, selected_change
from convergence_engine_kernel.errors import InvalidArgument, KernelError
from convergence_engine_kernel.identity import uuid_version
from convergence_engine_kernel.lint.config import merge_policy_in
from convergence_engine_kernel.versions.change_records import (
    CHANGE_RECORDS_DIRECTORY,
    CHANGE_UUID_FIELD,
    CHANGE_UUID_VERSION,
    front_matter_fields,
)

CHANGE_TRAILER_COMMANDS = frozenset(
    {"add-change-trailer", "add-missing-change-trailers", "add-assumption-trailers", "select-change", "write-changed-paths"}
)
PREFIX = "engine-document"


def covered_document_argument(text: str) -> tuple[str, str]:
    document_uuid, separator, effect = text.partition("=")
    if not separator or not document_uuid or not effect:
        raise argparse.ArgumentTypeError(f"`{text}` is not UUID=EFFECT")
    return document_uuid, effect


def change_records_on_disk(root: Path) -> list[ChangeRecord]:
    """Every Change record in the working tree, committed or not."""
    found = []
    for path in sorted((root / CHANGE_RECORDS_DIRECTORY).rglob("*.md")):
        fields = front_matter_fields(path.read_text(encoding="utf-8")) or {}
        change_uuid = fields.get(CHANGE_UUID_FIELD)
        if isinstance(change_uuid, str) and uuid_version(change_uuid) == CHANGE_UUID_VERSION:
            found.append(ChangeRecord(change_uuid, path.relative_to(root).as_posix(), fields))
    return found


def open_change_named(root: Path, name: str) -> ChangeRecord:
    """The open Change a UUID or slug names, in the working tree."""
    merged = merged_change_uuids(root)
    matches = [document for document in change_records_on_disk(root) if name in (document.change_uuid, document.fields.get("change_slug"))]
    if not matches:
        raise InvalidArgument(f"no Change record in {CHANGE_RECORDS_DIRECTORY}/ has the UUID or slug `{name}`")
    if len(matches) > 1:
        raise InvalidArgument(f"`{name}` names {len(matches)} Changes: give the UUID")
    if matches[0].change_uuid in merged:
        raise InvalidArgument(f"Change {matches[0].change_uuid} is already on the default branch: a new commit needs a new Change")
    return matches[0]


def select_new_change(root: Path, document_path: Path) -> None:
    """Select a Change just created, so the commits that follow name it; outside git it is only created."""
    fields = front_matter_fields(document_path.read_text(encoding="utf-8")) or {}
    try:
        select_change(root, str(fields[CHANGE_UUID_FIELD]))
    except KernelError:
        return
    print(f"{PREFIX}: selected it for this worktree's commits (select-change to choose another)", file=sys.stderr)


def _select(root: Path, arguments: argparse.Namespace) -> int:
    if arguments.clear:
        clear_selected_change(root)
        print(f"{PREFIX}: no Change is selected in this worktree")
        return 0
    if arguments.change is not None:
        select_change(root, open_change_named(root, arguments.change).change_uuid)
    current = selected_change(root)
    print(current if current else f"{PREFIX}: no Change is selected in this worktree")
    return 0


def _trail(root: Path, arguments: argparse.Namespace) -> int:
    outcome = add_change_trailer(root, Path(arguments.message_file).resolve(), merge_policy_in(root))
    if outcome.message is None:
        print(f"{PREFIX}: commit refused: {outcome.note}", file=sys.stderr)
        return 1
    return 0


def _repair(root: Path, arguments: argparse.Namespace) -> int:
    result = add_missing_change_trailers(root, merge_policy_in(root), dict(arguments.assign), arguments.dry_run)
    plan = result.plan
    for commit, change_uuids in plan.trailers.items():
        print(f"{commit}: Change-UUID {', '.join(change_uuids)}")
    for commit, why in plan.refusals.items():
        print(f"{commit}: cannot be assigned: {why}", file=sys.stderr)
    for commit in plan.pushed_untrailered:
        print(f"{commit}: already pushed, so never rewritten; it stays without its trailer", file=sys.stderr)
    if plan.refusals:
        print(f"{PREFIX}: nothing rewritten: assign each refused commit (--assign COMMIT=CHANGE) and run again", file=sys.stderr)
        return 1
    if result.new_head is not None:
        print(f"{PREFIX}: {len(result.rewritten)} commit(s) made again; the branch is now at {result.new_head}")
    elif not plan.trailers:
        print(f"{PREFIX}: every unpushed commit already names its Change, or needs none")
    return 1 if plan.pushed_untrailered else 0


def _add_assumption_trailers(root: Path, arguments: argparse.Namespace) -> int:
    assignments: dict[str, list[str]] = {}
    for commit, assumption_uuid in arguments.assignment:
        assignments.setdefault(commit, []).append(assumption_uuid)
    rewritten = add_assumption_trailers(root, assignments, arguments.dry_run)
    if arguments.dry_run:
        for commit, assumption_uuids in assignments.items():
            print(f"{PREFIX}: would add to {commit}: {', '.join(assumption_uuids)}")
        return 0
    for old, new in rewritten.items():
        print(f"{PREFIX}: {old} is now {new}")
    return 0


def run_change_trailer_command(root: Path, arguments: argparse.Namespace) -> int:
    try:
        if arguments.command == "add-change-trailer":
            return _trail(root, arguments)
        if arguments.command == "add-missing-change-trailers":
            return _repair(root, arguments)
        if arguments.command == "add-assumption-trailers":
            return _add_assumption_trailers(root, arguments)
        if arguments.command == "select-change":
            return _select(root, arguments)
        for written in write_changed_paths(root, arguments.base, merge_policy_in(root)):
            print(written)
        return 0
    except KernelError as error:
        print(f"{PREFIX}: {error}", file=sys.stderr)
        return 2
