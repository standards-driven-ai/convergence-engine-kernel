"""A small generated git repository for the version index's tests: documents, Change records, and requests merged three ways."""

import os
import subprocess
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.versions.change_records import change_record_folder

MERGE_METHODS = ("merge", "squash", "rebase")
DAY_MILLISECONDS = 86_400_000
FIRST_DAY_MILLISECONDS = 1_796_000_000_000  # 2026-11-30


def standing_uuid(number: int) -> str:
    return str(uuid.UUID(int=number, version=4))


def change_uuid(number: int, day: int = 0) -> str:
    """A version 7 UUID minted `day` days after the first day, distinct by `number`."""
    milliseconds = FIRST_DAY_MILLISECONDS + day * DAY_MILLISECONDS
    return str(uuid.UUID(int=(milliseconds << 80) | number, version=7))


@dataclass(frozen=True)
class Covered:
    document_uuid: str
    effect: str
    document_kind: str = "decision"
    document_title: str = "A record"


def document_text(document_uuid: str, slug: str, body: str, extra_front_matter: str = "") -> str:
    return f'---\ndecision_uuid: {document_uuid}\ndecision_slug: {slug}\ntitle: "{slug}"\ndocument_schema_version: 2\n{extra_front_matter}---\n\n# {slug}\n\n{body}\n'  # noqa: E501


def change_text(change: str, covered: Sequence[Covered], note: str = "", title: str = "A Change") -> str:
    entries = "".join(
        f"  - {{document_kind: {item.document_kind}, document_uuid: {item.document_uuid}, "
        f'document_title: "{item.document_title}", effect: {item.effect}}}\n'
        for item in covered
    )
    return f'---\nchange_uuid: {change}\nchange_slug: change\ntitle: "{title}"\ndocument_schema_version: 2\ncovers_documents:\n{entries}---\n\n# {title}\n\n{note}\n'  # noqa: E501


class Repository:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.clock = 1_796_000_000
        path.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *arguments: str) -> str:
        self.clock += 60
        stamp = f"{self.clock} +0000"
        environment = {**os.environ, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
        completed = subprocess.run(["git", "-C", str(self.path), *arguments], capture_output=True, text=True, env=environment, check=True)
        return completed.stdout.strip()

    def write(self, relative: str, text: str) -> None:
        target = self.path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def commit(self, message: str, change: str | None = None) -> str:
        self.git("add", "-A")
        trailer = f"\n\nChange-UUID: {change}" if change else ""
        self.git("commit", "-q", "--allow-empty", "-m", message + trailer)
        return self.git("rev-parse", "HEAD")

    def write_change(self, change: str, covered: Sequence[Covered], note: str = "", title: str = "A Change") -> str:
        path = f"{change_record_folder(change)}/{change}.md"
        self.write(path, change_text(change, covered, note, title))
        return path

    def head(self) -> str:
        return self.git("rev-parse", "HEAD")

    def start_branch(self, name: str, base: str = "main") -> None:
        self.git("checkout", "-q", "-b", name, base)

    def merge(self, branch: str, method: str) -> str:
        """Merge a request branch into main by merge commit, squash or rebase; return main's new tip."""
        if method == "rebase":
            self.git("rebase", "-q", "main", branch)
            self.git("checkout", "-q", "main")
            self.git("merge", "-q", "--ff-only", branch)
        elif method == "squash":
            self.git("checkout", "-q", "main")
            self.git("merge", "-q", "--squash", branch)
            self.git("commit", "-q", "-m", f"Squash {branch}")
        else:
            self.git("checkout", "-q", "main")
            self.git("merge", "-q", "--no-ff", "-m", f"Merge {branch}", branch)
        return self.head()

    def request(
        self, branch: str, method: str, change: str, covered: Sequence[Covered], edits: dict[str, str], title: str = "A Change"
    ) -> str:
        """One request: a branch with one commit of edits and the Change record, merged by `method`."""
        self.start_branch(branch)
        for relative, text in edits.items():
            self.write(relative, text)
        self.write_change(change, covered, title=title)
        self.commit(f"Request {branch}", change)
        return self.merge(branch, method)
