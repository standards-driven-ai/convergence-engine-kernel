"""Which Change a commit belongs to: one fixed rule, pure (guideline:changes-and-commits § Which Change a Commit Belongs To).

1. An explicit choice: the `Change-UUID` trailer the commit message already carries, unless a path it commits is
   claimed only by other Changes.
2. Else the open Changes that claim the commit's paths: a Change claims its own record, each document it declares in
   `covers_documents`, and each path in its `changed_paths`. Exactly one claiming every claimed path wins, unless another
   Change is selected in this worktree: then the commit is refused, never credited silently to the claiming Change.
3. Else none, where every path it commits is a backlog item or a run log, which need no Change (`needs_no_change`), even
   with a Change selected: a backlog-only edit is no part of a Change that does not claim it.
4. Else the Change selected in this worktree.
5. Else none: refused where Changes are required, naming the commands that settle it.

A commit spanning several Changes is refused: split it. One exception: a commit whose Change migrates (declares a document
`migrated` in `covers_documents`) may also reshape other open Changes' own records, each changed only as the migration
chain writes it, with citations of what the commit renames rewritten to their new names (`reshaped`,
`record_reshaping`); those records are left out of the rule above, and never a record another Change covers.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from convergence_engine_kernel.backlog_only import is_backlog_item_path, is_run_log_path
from convergence_engine_kernel.tool_commands import runnable

SELECT_COMMAND = runnable("engine-document") + " select-change"
NEW_CHANGE_COMMAND = runnable("engine-document") + " new change"
SPLIT = "split this commit, one Change to a commit"
NEEDS_NO_CHANGE_REASON = "only backlog items and run logs, which need no Change"


def needs_no_change(paths: Iterable[str]) -> bool:
    """Whether a commit changing these paths needs no Change: it changes something, and only backlog items and run logs."""
    changed = list(paths)
    return bool(changed) and all(is_backlog_item_path(path) or is_run_log_path(path) for path in changed)


@dataclass(frozen=True)
class OpenChange:
    """A Change record on the branch that has not reached the default branch, as it stands in the commit being made."""

    change_uuid: str
    document_path: str
    covered_document_uuids: frozenset[str]
    changed_paths: frozenset[str]
    migrates: bool = False  # it declares a document `migrated` in `covers_documents`


@dataclass(frozen=True)
class Assigned:
    change_uuids: tuple[str, ...]  # empty: the commit names no Change, which only a repository not requiring Changes allows
    reason: str


@dataclass(frozen=True)
class Refused:
    message: str


def claims(open_changes: Iterable[OpenChange], document_uuid_at: Mapping[str, str]) -> dict[str, frozenset[str]]:
    """Each path, mapped to the open Changes that claim it. `document_uuid_at` maps a path to the UUID of the document there."""
    claimed: dict[str, set[str]] = {}
    changes = list(open_changes)
    for change in changes:
        claimed.setdefault(change.document_path, set()).add(change.change_uuid)
        for path in change.changed_paths:
            claimed.setdefault(path, set()).add(change.change_uuid)
    for path, document_uuid in document_uuid_at.items():
        for change in changes:
            if document_uuid in change.covered_document_uuids:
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
    if selected is not None and selected != winner:
        unclaimed = sorted(paths - owned.keys())
        if unclaimed:
            return Refused(
                f"{', '.join(owned)} belong to Change {winner}, and {', '.join(unclaimed)} would go with them, though Change "
                f"{selected} is selected: {SPLIT}, or name the Change explicitly"
            )
        return Refused(
            f"{', '.join(owned)} belong to Change {winner}, though Change {selected} is selected: commit it under "
            f"{winner} with `git commit --trailer 'Change-UUID: {winner}'` or `{SELECT_COMMAND} {winner}`, or {SPLIT}"
        )
    return Assigned((winner,), "claimed by its paths")


def assign_change(
    explicit: tuple[str, ...],
    paths: frozenset[str],
    claimed: Mapping[str, frozenset[str]],
    selected: str | None,
    open_change_uuids: frozenset[str],
    changes_required: bool,
    reshaped: frozenset[str] = frozenset(),
    migrating: frozenset[str] = frozenset(),
) -> Assigned | Refused:
    """The Change a commit belongs to, by the rule in this module's docstring. `reshaped` are the staged Change records
    changed only as the migration chain writes them; `migrating` the open Changes that declare a document `migrated`."""
    rest = paths - reshaped
    if reshaped and rest:
        found = _assign(explicit, rest, claimed, selected, open_change_uuids, changes_required)
        if isinstance(found, Assigned) and len(found.change_uuids) == 1 and found.change_uuids[0] in migrating:
            return Assigned(
                found.change_uuids, f"{found.reason}; it reshapes {len(paths & reshaped)} other Change records as its migration writes them"
            )
    return _assign(explicit, paths, claimed, selected, open_change_uuids, changes_required)


def _assign(
    explicit: tuple[str, ...],
    paths: frozenset[str],
    claimed: Mapping[str, frozenset[str]],
    selected: str | None,
    open_change_uuids: frozenset[str],
    changes_required: bool,
) -> Assigned | Refused:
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
    if changes_required and needs_no_change(paths):
        return Assigned((), NEEDS_NO_CHANGE_REASON)
    if selected is not None:
        if selected not in open_change_uuids:
            return Refused(f"the Change selected in this worktree, {selected}, is not open on this branch: {_how_to_name()}")
        return Assigned((selected,), "selected in this worktree")
    if changes_required:
        return Refused(f"it names no Change, and this repository requires one: {_how_to_name()}")
    return Assigned((), "no Change named, none required")
