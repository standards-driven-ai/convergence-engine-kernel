"""The paths a danger setting of the Assumptions lock is read on: the files committed under an Assumption that are present
or moved, each at its current path, else the paths of the Changes that rely on it
(decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap, rule 7).

The files come from the one reader the context tool's index is (`store.committed_files`), so repairs, releases and the
paths a squash-merging repository stores count here exactly as they do in the tool's answer. Effects: refreshes and reads
the index, and reads git history for the relying Changes' paths.
"""

from collections.abc import Iterable, Mapping
from pathlib import Path

from convergence_engine_kernel.change_trailers.assumption_trailers import never_rests
from convergence_engine_kernel.change_trailers.history_paths import paths_named_in_history
from convergence_engine_kernel.context_retrieval import store
from convergence_engine_kernel.context_retrieval.index import open_current_index


def danger_setting_paths(root: Path, relying_changes: Mapping[str, Iterable[str]]) -> dict[str, list[str]]:
    """For each Assumption, the paths its danger settings are read on; `relying_changes` gives each Assumption the Changes
    that list it in `relies_on_assumptions`, read only where no commit names the Assumption."""
    opened = open_current_index(root, find_pinned_kernel=False)
    try:
        rows = store.committed_files(opened.conn, root, list(relying_changes))
    finally:
        opened.conn.close()
    found: dict[str, list[str]] = {assumption_uuid: [] for assumption_uuid in relying_changes}
    for row in rows:
        if row.state != store.GONE and not never_rests(row.path) and row.current_path not in found[row.assumption_uuid]:
            found[row.assumption_uuid].append(row.current_path)
    unnamed = [assumption_uuid for assumption_uuid, paths in found.items() if not paths]
    if unnamed:
        by_change = paths_named_in_history(root)
        for assumption_uuid in unnamed:
            paths = {path for change in relying_changes[assumption_uuid] for path in by_change.get(change, ()) if not never_rests(path)}
            found[assumption_uuid] = sorted(paths)
    return found
