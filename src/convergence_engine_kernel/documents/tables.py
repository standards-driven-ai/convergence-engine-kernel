"""Re-sorting the tables git merges by union, the repair `TABLE_ORDER` names."""

import subprocess
from pathlib import Path

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.lint.changes import union_merged_paths
from convergence_engine_kernel.lint.table_checks import sorted_table_text


def _tracked_markdown(root: Path) -> list[str]:
    completed = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", "*.md"], capture_output=True, text=True, check=False)
    return [path for path in completed.stdout.split("\0") if path] if completed.returncode == 0 else []


def sort_union_tables(root: Path) -> list[str]:
    """Re-sort each union-merged table whose order or duplicate rows need it; return the paths changed."""
    changed = []
    for relative in sorted(union_merged_paths(root, _tracked_markdown(root))):
        path = root / relative
        text = path.read_text(encoding="utf-8")
        repaired = sorted_table_text(text)
        if repaired != text:
            replace_atomically(path, repaired)
            changed.append(relative)
    return changed
