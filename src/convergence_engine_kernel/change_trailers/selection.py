"""The Change selected in one worktree: kept in that worktree's own git directory, so it is never committed and no other
worktree sees it."""

from pathlib import Path

from convergence_engine_kernel.change_trailers import git

SELECTION_FILE = "convergence-engine/selected-change"


def _selection_path(root: Path) -> Path:
    return git.git_directory(root) / SELECTION_FILE


def selected_change(root: Path) -> str | None:
    path = _selection_path(root)
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8").strip() or None


def select_change(root: Path, change_uuid: str) -> None:
    path = _selection_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(change_uuid + "\n", encoding="utf-8")


def clear_selected_change(root: Path) -> None:
    _selection_path(root).unlink(missing_ok=True)
