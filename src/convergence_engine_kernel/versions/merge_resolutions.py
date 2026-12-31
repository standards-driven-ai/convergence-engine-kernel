"""What a merge commit resolved by hand, and which Changes each resolved path belongs to.

A clean merge is one whose tree is the tree git's own merge of its parents gives without conflict. Any other merge
resolved something: each path it had to resolve (a conflicted path, or one it left differing from git's merge) belongs to
each Change whose commits, on either side since the merge base, touched it. The merge carries those Changes' trailers
(guideline:changes-and-commits), and the version it makes lists them (guideline:versioning § A Document's Number).
"""

from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.versions import history


@dataclass(frozen=True)
class MergeResolution:
    clean: bool
    changes_by_path: dict[str, tuple[str, ...]]  # each resolved path, to the Changes whose commits touched it, oldest first

    @property
    def resolved_paths(self) -> frozenset[str]:
        return frozenset(self.changes_by_path)

    @property
    def resolved_change_uuids(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(change_uuid for changes in self.changes_by_path.values() for change_uuid in changes))


CLEAN = MergeResolution(True, {})


def merge_resolution(root: Path, parents: tuple[str, ...], tree: str) -> MergeResolution:
    """What a merge of `parents` into `tree` resolved. A merge of more than two parents is one git made itself, so clean."""
    if len(parents) != 2:
        return CLEAN
    first, second = parents
    clean, merged_tree, conflicted = history.merge_tree(root, first, second)
    if clean and merged_tree == tree:
        return CLEAN
    resolved = conflicted | history.tree_differences(root, merged_tree, tree)
    base = history.merge_base(root, first, second)
    changes_by_path: dict[str, dict[str, None]] = {path: {} for path in resolved}
    for side in (first, second):
        for commit in history.own_commit_changes(root, side, base) if base else []:
            for change in commit.paths:
                if change.path in changes_by_path:
                    changes_by_path[change.path].update(dict.fromkeys(commit.change_uuids))
    return MergeResolution(False, {path: tuple(changes) for path, changes in sorted(changes_by_path.items())})
