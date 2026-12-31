"""The `commit-msg` hook's work: add the commit's `Change-UUID` trailer, or refuse the commit.

- A merge (MERGE_HEAD present) that git made cleanly carries no trailer. A merge that resolved anything carries the
  trailer of each Change it resolves (`merges`); when no Change's commits touched what it resolved, the ordinary rule
  names one.
- A squash (`git merge --squash`, SQUASH_MSG present) carries one trailer for each Change whose record it adds, and
  several only where squash merging is allowed.
- Any other commit belongs to the one Change `assignment.assign_change` names.

The `Relies-On-Assumption-UUID` trailers the committer writes, read from the message's trailer block alone, are kept. The
commit is refused when one names no Assumption record in the tree being committed, when it is a merge or a squash (whose
files were committed, or are stored, under the Assumption already), or when it holds a Change or Assumption record, which
never rests on an Assumption: a commit naming an Assumption holds only files resting on every Assumption it names.

A `Repairs-Assumption-Path` or `Releases-Assumption-Path` trailer (`{assumption_uuid} {path}`) corrects, on a later commit
that may change nothing, the files committed under an Assumption: a file that rests on it and no commit named, or one
named that does not rest on it. Each is refused on a merge or a squash, where it names no Assumption record in the tree
being committed, or where it is malformed; a repair is refused for a file not in that tree, and for a Change or
Assumption record, which never rests on an Assumption.
"""

from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.assignment import Assigned, Refused, assign_change, claims
from convergence_engine_kernel.change_trailers.assumption_trailers import never_rests, unknown_assumptions
from convergence_engine_kernel.change_trailers.branch_changes import (
    INDEX,
    change_records,
    document_uuids_at,
    merged_change_uuids,
    open_changes,
)
from convergence_engine_kernel.change_trailers.commit_renames import read_commit_renames
from convergence_engine_kernel.change_trailers.merges import merge_outcome
from convergence_engine_kernel.change_trailers.record_reshaping import is_migration_reshape
from convergence_engine_kernel.change_trailers.selection import selected_change
from convergence_engine_kernel.lint.config import MergePolicy
from convergence_engine_kernel.versions.history import ASSUMPTION_TRAILER, RELEASE_TRAILER, REPAIR_TRAILER, path_trailer

SQUASH_REFUSED = "squash merging is off in this repository (squash_merge_allowed in .engine-lint.yaml): merge by merge commit instead"


@dataclass(frozen=True)
class TrailerOutcome:
    message: str | None  # the message to write back; None when the commit is refused
    note: str  # what was decided, or why the commit is refused


def _ordinary(root: Path, explicit: tuple[str, ...], policy: MergePolicy, paths: frozenset[str] | None = None) -> Assigned | Refused:
    """By the ordinary rule, over `paths` (default: every path the index changes)."""
    merged = merged_change_uuids(root)
    changes = open_changes(root, INDEX, merged)
    paths = git.staged_paths(root) if paths is None else paths
    head = "HEAD" if git.resolve(root, "HEAD") else None
    claimed = claims(changes, document_uuids_at(root, [INDEX, *([head] if head else [])], paths))
    return assign_change(
        explicit,
        paths,
        claimed,
        selected_change(root),
        frozenset(change.change_uuid for change in changes),
        policy.changes_required,
        _reshaped_records(root, paths, [change.document_path for change in changes]) if head else frozenset(),
        frozenset(change.change_uuid for change in changes if change.migrates),
    )


def _reshaped_records(root: Path, paths: frozenset[str], record_paths: list[str]) -> frozenset[str]:
    """The staged Change records, already at HEAD, that the index changes only by a reshape: as the migration chain
    writes them, with citations of what the staged change renames rewritten to their new names."""
    candidates = sorted(paths & set(record_paths))
    texts = git.read_objects(root, [name for path in candidates for name in (f"HEAD:{path}", f":{path}")])
    present = [path for path in candidates if f"HEAD:{path}" in texts and f":{path}" in texts]
    if not present:
        return frozenset()
    renames = read_commit_renames(root, "HEAD", "", paths)
    return frozenset(path for path in present if is_migration_reshape(path, texts[f"HEAD:{path}"], texts[f":{path}"], renames))


def _squashed_changes(root: Path) -> tuple[str, ...]:
    """The Changes whose records the staged squash adds."""
    before = {document.change_uuid for document in change_records(root, "HEAD")} if git.resolve(root, "HEAD") else set()
    return tuple(document.change_uuid for document in change_records(root, INDEX) if document.change_uuid not in before)


def trailered_message(root: Path, message: str, policy: MergePolicy) -> TrailerOutcome:
    """The commit message with its trailers, or why the commit is refused."""
    named = git.trailer_values(message, ASSUMPTION_TRAILER)
    if named:
        refused = _assumption_trailer_refusal(root, named)
        if refused is not None:
            return TrailerOutcome(None, refused)
    corrections = {key: git.trailer_values(message, key) for key in (REPAIR_TRAILER, RELEASE_TRAILER)}
    if any(corrections.values()):
        refused = _path_trailer_refusal(root, corrections)
        if refused is not None:
            return TrailerOutcome(None, refused)
    return _with_change_trailers(root, message, policy)


def _assumption_trailer_refusal(root: Path, named: tuple[str, ...]) -> str | None:
    """Why a commit may not carry these Assumption trailers, or None."""
    if git.git_path(root, "MERGE_HEAD").is_file():
        return f"a merge carries no {ASSUMPTION_TRAILER} trailer: its files were committed under their Assumptions already"
    if git.git_path(root, "SQUASH_MSG").is_file():
        return f"a squash carries no {ASSUMPTION_TRAILER} trailer: the relying Change stores each Assumption's paths (write-changed-paths)"
    unknown = unknown_assumptions(root, named, [INDEX])
    if unknown:
        return f"{ASSUMPTION_TRAILER} names no Assumption record in this commit's tree: {', '.join(unknown)}"
    documents = sorted(path for path in git.staged_paths(root) if never_rests(path))
    if documents:
        return (
            f"a commit naming an Assumption holds only files resting on every Assumption it names, and a Change or Assumption "
            f"record never does: commit {', '.join(documents)} on its own"
        )
    return None


def _path_trailer_refusal(root: Path, corrections: dict[str, tuple[str, ...]]) -> str | None:
    """Why a commit may not carry these repair and release trailers, or None."""
    keys = " or ".join(key for key, values in corrections.items() if values)
    if git.git_path(root, "MERGE_HEAD").is_file() or git.git_path(root, "SQUASH_MSG").is_file():
        return f"a merge or a squash carries no {keys} trailer: make the correction on a commit of its own"
    pairs: dict[str, list[tuple[str, str]]] = {}
    for key, values in corrections.items():
        for value in values:
            pair = path_trailer(value)
            if pair is None:
                return f"{key}: `{value}` is not `ASSUMPTION_UUID PATH`"
            pairs.setdefault(key, []).append(pair)
    unknown = unknown_assumptions(root, (uuid for found in pairs.values() for uuid, _ in found), [INDEX])
    if unknown:
        return f"{keys} names no Assumption record in this commit's tree: {', '.join(unknown)}"
    repaired = [path for _, path in pairs.get(REPAIR_TRAILER, [])]
    documents = sorted(path for path in repaired if never_rests(path))
    if documents:
        return f"{REPAIR_TRAILER} names {', '.join(documents)}: a Change or Assumption record never rests on an Assumption"
    held = frozenset(git.run(root, "ls-files", "-z", "--full-name", "--", *repaired).split("\0")) - {""}
    missing = sorted(set(repaired) - held)
    if missing:
        return f"{REPAIR_TRAILER} names {', '.join(missing)}, which is not in this commit's tree"
    return None


def _with_change_trailers(root: Path, message: str, policy: MergePolicy) -> TrailerOutcome:
    explicit = git.trailer_values(message)
    paths: frozenset[str] | None = None
    merge_head = git.git_path(root, "MERGE_HEAD")
    if merge_head.is_file():
        parents = (git.run(root, "rev-parse", "HEAD").strip(), merge_head.read_text(encoding="ascii").split()[0])
        outcome = merge_outcome(root, parents, git.staged_tree(root))
        if outcome.clean:
            if explicit:
                return TrailerOutcome(None, "a clean merge carries no Change-UUID trailer: remove it")
            return TrailerOutcome(message, "a clean merge: no trailer")
        if outcome.resolved_change_uuids:
            return TrailerOutcome(
                git.with_trailers(message, outcome.resolved_change_uuids), "a merge resolving conflicts: the Changes it resolves"
            )
        paths = outcome.resolved_paths
    elif git.git_path(root, "SQUASH_MSG").is_file():
        squashed = explicit or _squashed_changes(root)
        if len(squashed) > 1 and not policy.squash_merge_allowed:
            return TrailerOutcome(None, SQUASH_REFUSED)
        if squashed:
            return TrailerOutcome(git.with_trailers(message, squashed), "a squash: one trailer for each Change it adds")
    found = _ordinary(root, explicit, policy, paths)
    if isinstance(found, Refused):
        return TrailerOutcome(None, found.message)
    if not found.change_uuids:
        return TrailerOutcome(message, found.reason)
    return TrailerOutcome(git.with_trailers(message, found.change_uuids), f"Change {found.change_uuids[0]}: {found.reason}")


def add_change_trailer(root: Path, message_file: Path, policy: MergePolicy) -> TrailerOutcome:
    """Rewrite the message file with its trailers; a refused commit's file is left as it was."""
    message = message_file.read_text(encoding="utf-8")
    outcome = trailered_message(root, message, policy)
    if outcome.message is not None and outcome.message != message:
        message_file.write_text(outcome.message, encoding="utf-8")
    return outcome
