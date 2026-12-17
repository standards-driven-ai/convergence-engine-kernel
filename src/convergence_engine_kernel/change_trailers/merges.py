"""Whether a merge commit only merged, or also resolved conflicts, and which Changes it resolves.

A clean merge is one whose tree is the tree git's own merge of its parents gives without conflict: it carries no trailer.
Any other merge resolved something, by hand: it carries the trailer of each Change whose commits, on either side since
the merge base, touched a path it had to resolve (a conflicted path, or one it left differing from git's merge).
"""

from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.change_trailers import git


@dataclass(frozen=True)
class MergeOutcome:
    clean: bool
    resolved_paths: frozenset[str]
    resolved_change_uuids: tuple[str, ...]


def merge_outcome(root: Path, parents: tuple[str, ...], tree: str) -> MergeOutcome:
    """What a merge of `parents` into `tree` did. A merge of more than two parents is one git made itself, so clean."""
    if len(parents) != 2:
        return MergeOutcome(True, frozenset(), ())
    first, second = parents
    clean, merged_tree, conflicted = git.merge_tree(root, first, second)
    if clean and merged_tree == tree:
        return MergeOutcome(True, frozenset(), ())
    resolved = conflicted | git.tree_differences(root, merged_tree, tree)
    base = git.merge_base(root, first, second)
    changes: dict[str, None] = {}
    for side in (first, second):
        for commit in git.commits_in_range(root, base, side) if base else []:
            if not commit.is_merge and resolved & set(commit.paths):
                changes.update(dict.fromkeys(commit.change_uuids))
    return MergeOutcome(False, resolved, tuple(changes))
