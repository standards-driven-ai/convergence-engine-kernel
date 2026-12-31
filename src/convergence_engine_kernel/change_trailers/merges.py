"""Whether a merge commit only merged, or also resolved conflicts, and which Changes it resolves.

A clean merge carries no trailer. Any other merge resolved something, by hand: it carries the trailer of each Change
whose commits, on either side since the merge base, touched a path it had to resolve (`versions.merge_resolutions`).
"""

from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.versions.merge_resolutions import merge_resolution


@dataclass(frozen=True)
class MergeOutcome:
    clean: bool
    resolved_paths: frozenset[str]
    resolved_change_uuids: tuple[str, ...]


def merge_outcome(root: Path, parents: tuple[str, ...], tree: str) -> MergeOutcome:
    """What a merge of `parents` into `tree` did."""
    resolution = merge_resolution(root, parents, tree)
    return MergeOutcome(resolution.clean, resolution.resolved_paths, resolution.resolved_change_uuids)
