"""engine-migrate: bring a repository's machine-read files to the shape the pinned kernel reads.

Run when the kernel pin moves, as one Change marked as a correction. First it moves the configuration files of the layout
before `.engine-configuration/` into it (settings/old_layout.py), so a repository's settings and the kernel that reads them
move in the same pull request; then it moves records whose kind's home changed, rewriting every reference to them
(migrations/moves.py); then it brings each file to its kind's current shape (migrations/steps.py). `--check` changes
nothing and exits 1 when a file is still in an older shape or home. Running it twice changes nothing.
"""

import argparse
import os
import sys
from pathlib import Path

import yaml

from convergence_engine_kernel.atomic_files import replace_atomically
from convergence_engine_kernel.configuration.keys import kernel_configuration_keys
from convergence_engine_kernel.configuration.old_layout import holds_old_layout, new_layout
from convergence_engine_kernel.configuration.resolution import CONFIGURATION_DIRECTORY, LOCAL_DIRECTORY
from convergence_engine_kernel.configuration.sources import kernel_defaults_by_section
from convergence_engine_kernel.errors import MalformedRecord
from convergence_engine_kernel.migrations.moves import DECISION_MONTH_FOLDERS, decision_moves, text_after_moves
from convergence_engine_kernel.migrations.steps import migrated, migrated_paths, pending_steps
from convergence_engine_kernel.yaml_loading import load_yaml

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


SETTINGS_INTO_ONE_DIRECTORY = "settings-into-one-directory"
LOCAL_IGNORE_LINE = f"{CONFIGURATION_DIRECTORY}/{LOCAL_DIRECTORY}/"
_SETTINGS_HEADER = "# Moved by engine-migrate ({step}); this layer names only what it changes. Every key: registry:configuration-keys.\n"


def _ignored_local_settings(text: str) -> str:
    """`.gitignore` with the local configuration directory ignored. The old local files' lines stay: another checkout of the
    repository keeps its own until it runs this move (backlog:remove-the-old-configuration-layout-reader)."""
    lines = text.splitlines()
    if LOCAL_IGNORE_LINE not in (line.strip() for line in lines):
        lines += ["# This checkout's own settings: private strings, paths on this machine; never committed", LOCAL_IGNORE_LINE]
    return "\n".join(lines) + "\n"


class ConfigurationMoveBlocked(Exception):
    """The settings move would overwrite a file of the new layout."""


def _move_configuration(root: Path, paths: list[str], check: bool) -> int:
    """Move the old layout's configuration files into `.engine-configuration/`; the number of files still to move. A new file that
    exists already is never overwritten: it is reported, and that move left to the repository's owner."""
    old = holds_old_layout([path for path in paths if not path.startswith("tests/fixtures/")])
    if not old:
        return 0
    if check:
        for path in old:
            print(f"engine-migrate: {path} needs {SETTINGS_INTO_ONE_DIRECTORY}")
        return len(old)
    parsed = {path: load_yaml((root / path).read_text(encoding="utf-8")) for path in old}
    try:
        files = new_layout(parsed, kernel_configuration_keys(), kernel_defaults_by_section())
    except MalformedRecord as error:
        raise ConfigurationMoveBlocked(str(error)) from error
    existing = sorted(relative for relative in files if (root / relative).exists())
    if existing:
        raise ConfigurationMoveBlocked(
            f"{', '.join(existing)} exist already beside {', '.join(old)}; merge the old files into them by hand"
        )
    for relative, values in sorted(files.items()):
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        text = yaml.safe_dump(values, sort_keys=False, allow_unicode=True, width=120)
        replace_atomically(root / relative, _SETTINGS_HEADER.format(step=SETTINGS_INTO_ONE_DIRECTORY) + text)
    for path in old:
        (root / path).unlink()
    ignore = root / ".gitignore"
    replace_atomically(ignore, _ignored_local_settings(ignore.read_text(encoding="utf-8") if ignore.is_file() else ""))
    print(f"engine-migrate: {len(old)} configuration file(s) moved by {SETTINGS_INTO_ONE_DIRECTORY} into {len(files)}")
    return len(old)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="engine-migrate", description="Bring machine-read files to the pinned kernel's shapes.")
    parser.add_argument("root", nargs="?", default=".", help="the repository root (default: the current directory)")
    parser.add_argument("--check", action="store_true", help="change nothing; exit 1 when a file is in an older shape")
    arguments = parser.parse_args(argv)
    root = Path(arguments.root).resolve()
    try:
        outstanding = _move_configuration(root, _all_files(root), arguments.check)
    except ConfigurationMoveBlocked as blocked:
        print(f"engine-migrate: not moved: {blocked}", file=sys.stderr)
        return 1
    outstanding += _move_records(root, _all_files(root), arguments.check)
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
    if arguments.check:
        return 1 if outstanding else 0
    print(f"engine-migrate: {outstanding} file(s) migrated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
