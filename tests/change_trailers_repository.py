"""A temporary git repository for the Change-trailer tests, with the commit-msg hook installed as `task install` does."""

import subprocess
import sys
import uuid
from pathlib import Path

import yaml

from convergence_engine_kernel.versions.change_records import change_record_folder

LINT_CONFIG = {"governed_dirs": ["changes", "decisions", "guidelines"]}
HOOK = f'#!/bin/sh\nexec "{sys.executable}" -m convergence_engine_kernel.records.cli add-change-trailer "$1"\n'
RECORD_UUID = "4b0c5c8e-6f3a-4d2b-9c1e-0a1b2c3d4e5f"
OTHER_RECORD_UUID = "5c1d6d9f-7a4b-4e3c-8d2f-1b2c3d4e5f60"


def change_uuid(number: int) -> str:
    """A version 7 UUID minted on 2026-12-15 at a distinct millisecond."""
    milliseconds = 1_797_300_000_000 + number
    return str(uuid.UUID(int=(milliseconds << 80) | (0x7 << 76) | (0x2 << 62) | number))


def record_text(record_uuid: str, slug: str, body: str) -> str:
    return f'---\nguideline_uuid: {record_uuid}\nguideline_slug: {slug}\ntitle: "{slug}"\n---\n\n# {slug}\n\n{body}\n'


class TrailerRepository:
    def __init__(self, root: Path, lint_config: dict[str, object] | None = None, hook: bool = True) -> None:
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "tester@example.org")
        self.git("config", "user.name", "Tester")
        self.git("config", "commit.gpgsign", "false")
        if hook:
            hooks = root / ".hooks"
            hooks.mkdir()
            (hooks / "commit-msg").write_text(HOOK, encoding="utf-8")
            (hooks / "commit-msg").chmod(0o755)
            self.git("config", "core.hooksPath", ".hooks")
        self.write(".engine-lint.yaml", yaml.safe_dump({**LINT_CONFIG, **(lint_config or {})}))

    def git(self, *arguments: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        completed = subprocess.run(["git", "-C", str(self.root), *arguments], capture_output=True, text=True, check=False)
        if check and completed.returncode != 0:
            raise AssertionError(f"git {' '.join(arguments)} failed: {completed.stderr}")
        return completed

    def write(self, path: str, text: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def change_path(self, number: int, slug: str) -> str:
        return f"{change_record_folder(change_uuid(number))}/{slug}.md"

    def write_change(self, number: int, slug: str, covers: tuple[tuple[str, str], ...] = (), extra: str = "") -> str:
        lines = [
            f"change_uuid: {change_uuid(number)}",
            f"change_slug: {slug}",
            f'title: "{slug}"',
            "scope: repository",
            "concerns: [change-control]",
        ]
        if covers:
            entries = ", ".join(f"{{record_uuid: {record}, effect: {effect}}}" for record, effect in covers)
            lines.append(f"covers_records: [{entries}]")
        path = self.change_path(number, slug)
        self.write(path, "---\n" + "\n".join(lines) + "\n" + extra + "---\n\n# " + slug + "\n")
        return path

    def commit(self, message: str, *extra: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        self.git("add", "-A")
        return self.git("commit", "-q", "-m", message, *extra, check=check)

    def head(self) -> str:
        return self.git("rev-parse", "HEAD").stdout.strip()

    def trailers(self, revision: str = "HEAD") -> list[str]:
        output = self.git("log", "-1", "--format=%(trailers:key=Change-UUID,valueonly)", revision).stdout
        return [line.strip() for line in output.splitlines() if line.strip()]

    def select(self, number: int) -> None:
        directory = Path(self.git("rev-parse", "--path-format=absolute", "--git-dir").stdout.strip()) / "convergence-engine"
        directory.mkdir(exist_ok=True)
        (directory / "selected-change").write_text(change_uuid(number) + "\n", encoding="utf-8")
