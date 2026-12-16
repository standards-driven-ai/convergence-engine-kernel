"""Which Change a commit belongs to: one fixed rule, pure (guideline:changes-and-commits § Which Change a Commit Belongs To).

1. An explicit choice: the `Change-UUID` trailer the commit message already carries, unless a path it commits is
   claimed only by other Changes.
2. Else the open Changes that claim the commit's paths: a Change claims its own record, each record it declares in
   `covers_records`, and each path in its `changed_paths`. Exactly one claiming every claimed path wins.
3. Else the Change selected in this worktree.
4. Else none: refused where Changes are required, naming the commands that settle it, unless every path it commits is a
   backlog item or a run log, which need no Change (`needs_no_change`).

A commit spanning several Changes is refused: split it.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.record_kinds import RUN_LOG_DIRECTORY, kernel_declared_kind
from convergence_engine_kernel.tool_commands import runnable

SELECT_COMMAND = runnable("engine-record") + " select-change"
NEW_CHANGE_COMMAND = runnable("engine-record") + " new change"
SPLIT = "split this commit, one Change to a commit"
# What a commit may hold and name no Change: backlog items at their home, and the review battery's run logs.
_BACKLOG_ITEM_HOME = re.compile(
    re.escape(kernel_declared_kind("backlog_item").homes[0]).replace(re.escape("{slug}"), "[a-z0-9]+(?:-[a-z0-9]+)*")
)
NEEDS_NO_CHANGE_REASON = "only backlog items and run logs, which need no Change"


def needs_no_change(paths: Iterable[str]) -> bool:
    """Whether a commit changing these paths needs no Change: it changes something, and only backlog items and run logs."""
    changed = list(paths)
    return bool(changed) and all(_BACKLOG_ITEM_HOME.fullmatch(path) or path.startswith(RUN_LOG_DIRECTORY + "/") for path in changed)


@dataclass(frozen=True)
class OpenChange:
    """A Change record on the branch that has not reached the default branch, as it stands in the commit being made."""

    change_uuid: str
    record_path: str
    covered_record_uuids: frozenset[str]
    changed_paths: frozenset[str]


@dataclass(frozen=True)
class Assigned:
    change_uuids: tuple[str, ...]  # empty: the commit names no Change, which only a repository not requiring Changes allows
    reason: str


@dataclass(frozen=True)
class Refused:
    message: str


def claims(open_changes: Iterable[OpenChange], record_uuid_at: Mapping[str, str]) -> dict[str, frozenset[str]]:
    """Each path, mapped to the open Changes that claim it. `record_uuid_at` maps a path to the UUID of the record there."""
    claimed: dict[str, set[str]] = {}
    changes = list(open_changes)
    for change in changes:
        claimed.setdefault(change.record_path, set()).add(change.change_uuid)
        for path in change.changed_paths:
            claimed.setdefault(path, set()).add(change.change_uuid)
    for path, record_uuid in record_uuid_at.items():
        for change in changes:
            if record_uuid in change.covered_record_uuids:
                claimed.setdefault(path, set()).add(change.change_uuid)
    return {path: frozenset(owners) for path, owners in claimed.items()}


def _how_to_name() -> str:
    return (
        f"name its Change with `git commit --trailer 'Change-UUID: <uuid>'`, select one for this worktree with "
        f"`{SELECT_COMMAND} <uuid-or-slug>`, or create one with `{NEW_CHANGE_COMMAND} …`"
    )


def _by_claims(paths: frozenset[str], claimed: Mapping[str, frozenset[str]], selected: str | None) -> Assigned | Refused | None:
    owned = {path: claimed[path] for path in sorted(paths) if path in claimed}
    if not owned:
        return None
    common = frozenset.intersection(*owned.values())
    if not common:
        listing = "; ".join(f"{path}: {', '.join(sorted(owners))}" for path, owners in owned.items())
        return Refused(f"its paths belong to different Changes ({listing}): {SPLIT}")
    if len(common) > 1:
        if selected is not None and selected in common:
            return Assigned((selected,), "selected, among the Changes claiming its paths")
        return Refused(f"its paths are claimed alike by {', '.join(sorted(common))}: {_how_to_name()}")
    (winner,) = common
    unclaimed = sorted(paths - owned.keys())
    if unclaimed and selected is not None and selected != winner:
        return Refused(
            f"{', '.join(owned)} belong to Change {winner}, and {', '.join(unclaimed)} would go with them, though Change "
            f"{selected} is selected: {SPLIT}, or name the Change explicitly"
        )
    return Assigned((winner,), "claimed by its paths")


def assign_change(
    explicit: tuple[str, ...],
    paths: frozenset[str],
    claimed: Mapping[str, frozenset[str]],
    selected: str | None,
    open_change_uuids: frozenset[str],
    changes_required: bool,
) -> Assigned | Refused:
    """The Change a commit belongs to, by the rule in this module's docstring."""
    if len(set(explicit)) > 1:
        return Refused(f"its message names {len(set(explicit))} Changes: {SPLIT}")
    if explicit:
        if explicit[0] not in open_change_uuids:
            return Refused(f"its message names Change {explicit[0]}, which is not open on this branch: {_how_to_name()}")
        others = sorted(path for path in paths if path in claimed and explicit[0] not in claimed[path])
        if others:
            return Refused(f"its message names Change {explicit[0]}, but {', '.join(others)} belong to other Changes: {SPLIT}")
        return Assigned((explicit[0],), "named in its message")
    found = _by_claims(paths, claimed, selected)
    if found is not None:
        return found
    if selected is not None:
        if selected not in open_change_uuids:
            return Refused(f"the Change selected in this worktree, {selected}, is not open on this branch: {_how_to_name()}")
        return Assigned((selected,), "selected in this worktree")
    if changes_required and not needs_no_change(paths):
        return Refused(f"it names no Change, and this repository requires one: {_how_to_name()}")
    if changes_required:
        return Assigned((), NEEDS_NO_CHANGE_REASON)
    return Assigned((), "no Change named, none required")
