"""engine-migrate: bring a repository's machine-read files to the shape the pinned kernel reads.

Run when the kernel pin moves, as one Change marked as a correction. First it moves records whose kind's home changed,
rewriting every reference to them (migrations/moves.py); then it brings each file to its kind's current shape
(migrations/steps.py); last it brings each copied record template's guidance to the pinned kernel's
(migrations/template_guidance.py). With `--existing-records-follow-templates` it also lists, for each template the kernel
updated, what each living record of its kind still needs (migrations/record_updates.py), one `work` line per item, and exits 3
so the list is not missed; without it, records follow just in time, when next edited. `--check` changes nothing and exits 1
when a file is still in an older shape or home. Running it twice changes nothing.
"""

import argparse
import os
import sys
from pathlib import Path, PurePosixPath

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.kernel_data import RECORD_TEMPLATES, read_template
from convergence_engine_kernel.migrations.moves import DECISION_MONTH_FOLDERS, decision_moves, text_after_moves
from convergence_engine_kernel.migrations.record_updates import record_work, template_changes
from convergence_engine_kernel.migrations.steps import migrated, migrated_paths, pending_steps
from convergence_engine_kernel.migrations.template_guidance import (
    TEMPLATE_GUIDANCE_REFRESH,
    copied_template_paths,
    kernel_template_names,
    with_kernel_guidance,
)
from convergence_engine_kernel.record_kinds import kernel_kinds

EXIT_WORK_OWED = 3  # the run left records to bring up to an updated template; never reported as done

# Never the repository's own: git's data, environments, caches, Claude Code's files, and standard modules fetched into the cache.
SKIPPED_DIRECTORIES = frozenset({".git", ".venv", ".uv-cache", ".claude", "__pycache__", ".engine-modules"})


def _all_files(root: Path) -> list[str]:
    found: list[str] = []
    for directory, subdirectories, file_names in os.walk(root):
        subdirectories[:] = [name for name in subdirectories if name not in SKIPPED_DIRECTORIES]
        relative = Path(directory).relative_to(root)
        found.extend((relative / name).as_posix() for name in file_names)
    return sorted(found)


def _text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def _move_records(root: Path, paths: list[str], check: bool) -> int:
    """Move each record whose home changed and rewrite every reference to it; the number of records still to move."""
    moves = decision_moves(paths, lambda name: (root / name).read_text(encoding="utf-8"))
    if check:
        for move in moves:
            print(f"engine-migrate: {move.old_path} needs {DECISION_MONTH_FOLDERS} (to {move.new_path})")
        return len(moves)
    if not moves:
        return 0
    for name in paths:
        text = _text(root / name)
        if text is None:
            continue
        new_name, new_text = text_after_moves(name, text, moves)
        if new_name != name:
            (root / new_name).parent.mkdir(parents=True, exist_ok=True)
            replace_atomically(root / new_name, new_text)
            (root / name).unlink()
        elif new_text != text:
            replace_atomically(root / name, new_text)
    print(f"engine-migrate: {len(moves)} record(s) moved by {DECISION_MONTH_FOLDERS}, and every reference to them rewritten")
    return len(moves)


def _records_of_template(paths: list[str], template_path: str) -> list[str]:
    """The living records whose kind is written from this template; a sealed record is never edited, so never listed."""
    kinds = kernel_kinds()
    found = []
    for path in paths:
        located = kinds.locate(PurePosixPath(path)) if path.endswith(".md") else None
        if located is not None and located.kind.template == template_path and not located.kind.is_sealed:
            found.append(path)
    return found


def _template_update_work(root: Path, paths: list[str], copy_path: str, copy_text: str, kernel_text: str) -> int:
    """Print what each living record still needs from the kernel's update of this template; the number of items."""
    changes = template_changes(copy_text, kernel_text)
    if not changes.any:
        return 0
    items = 0
    for record_path in _records_of_template(paths, f"{RECORD_TEMPLATES}/{PurePosixPath(copy_path).name}"):
        for item in record_work((root / record_path).read_text(encoding="utf-8"), changes):
            print(f"work\t{record_path}\t{item}")
            items += 1
    return items


def _refresh_template_guidance(root: Path, paths: list[str], check: bool, records_follow: bool = False) -> tuple[int, int]:
    """Bring each copied record template's guidance to the pinned kernel's; the number of copies that needed it, and, when
    records follow their templates in the same run, the number of work items left in the records."""
    stale = work = 0
    for name in copied_template_paths(paths, kernel_template_names()):
        text = (root / name).read_text(encoding="utf-8")
        kernel_text = read_template(PurePosixPath(name).name)
        if records_follow:
            work += _template_update_work(root, paths, name, text, kernel_text)
        refreshed = with_kernel_guidance(text, kernel_text)
        if refreshed == text:
            continue
        stale += 1
        if check:
            print(f"engine-migrate: {name} needs {TEMPLATE_GUIDANCE_REFRESH}")
        else:
            replace_atomically(root / name, refreshed)
            print(f"engine-migrate: {name}: applied {TEMPLATE_GUIDANCE_REFRESH}")
    return stale, work


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="engine-migrate", description="Bring machine-read files to the pinned kernel's shapes.")
    parser.add_argument("root", nargs="?", default=".", help="the repository root (default: the current directory)")
    parser.add_argument("--check", action="store_true", help="change nothing; exit 1 when a file is in an older shape")
    parser.add_argument(
        "--existing-records-follow-templates",
        action="store_true",
        help="for each record template the kernel updated, list what each living record of its kind still needs, one `work` line "
        "per item, and exit 3 while any is listed (default: records follow just in time, when next edited)",
    )
    arguments = parser.parse_args(argv)
    root = Path(arguments.root).resolve()
    outstanding = _move_records(root, _all_files(root), arguments.check)
    for name in migrated_paths(_all_files(root)):
        text = (root / name).read_text(encoding="utf-8")
        needed = pending_steps(name, text)
        if not needed:
            continue
        outstanding += 1
        if arguments.check:
            print(f"engine-migrate: {name} needs {', '.join(needed)}")
        else:
            replace_atomically(root / name, migrated(name, text))
            print(f"engine-migrate: {name}: applied {', '.join(needed)}")
    stale, work = _refresh_template_guidance(root, _all_files(root), arguments.check, arguments.existing_records_follow_templates)
    outstanding += stale
    if work:
        print(
            f"engine-migrate: {work} work item(s) left in records written to an updated template; apply each `work` line "
            "before the pin move is done (guideline:shapes-and-migrations § Migrating, 6)"
        )
    if arguments.check:
        return 1 if outstanding or work else 0
    print(f"engine-migrate: {outstanding} file(s) migrated")
    return EXIT_WORK_OWED if work else 0


if __name__ == "__main__":
    sys.exit(main())
