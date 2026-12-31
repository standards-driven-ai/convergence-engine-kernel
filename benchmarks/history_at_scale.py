"""How long lint's reads of history take on a synthetic repository with a long history of deleted documents.

    uv run --frozen python benchmarks/history_at_scale.py 10000 100000

Each size N gets a fresh repository whose history has N commits: each adds one backlog item and deletes the one before,
so N - 1 items are deleted, the most a history of N commits can hold, and the working tree stays small. `git
fast-import` writes the history. The script times the one `git log` that lists every deletion (run on every lint),
and finding the documents ten references name among the deleted ones: one `git cat-file --batch` reading every deleted
document's last text, and parsing only those whose UUID is named (run only when a reference names a document that is not
present).
"""

import argparse
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

from convergence_engine_kernel.document_kinds import kernel_kinds
from convergence_engine_kernel.lint.changes import deleted_files
from convergence_engine_kernel.lint.runner import RepositoryFiles, _retired_summaries, kernel_vocabularies

ITEM = """---
backlog_item_uuid: {item_uuid}
backlog_item_slug: item-{number}
title: "Item {number}"
scope: {{scope_kind: repository-wide}}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
written_by: {{member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc}}
trigger: on-request
concerns: [privacy]
cites_decisions: []
---

# Item {number}

## What

Something.

## Why It Matters

Because.

## Context to Resume

None.
"""


def item_uuid(number: int) -> str:
    return str(uuid.UUID(int=number + 1, version=4))


def history_stream(count: int) -> bytes:
    """A `git fast-import` stream of `count` commits on main."""
    parts: list[bytes] = []
    for number in range(count):
        content = ITEM.format(item_uuid=item_uuid(number), number=number).encode()
        commands = [f"M 644 inline backlog/item-{number}.md\ndata {len(content)}\n".encode() + content + b"\n"]
        if number:
            commands.append(f"D backlog/item-{number - 1}.md\n".encode())
        message = f"commit {number}".encode()
        header = f"commit refs/heads/main\ncommitter Bench <bench@example.invalid> {1_700_000_000 + number} +0000\n"
        header += f"data {len(message)}\n"
        parts.append(header.encode() + message + b"\n" + b"".join(commands))  # each commit continues the branch
    return b"".join(parts)


def build(root: Path, count: int) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "fast-import", "--quiet"], input=history_stream(count), check=True)
    subprocess.run(["git", "-C", str(root), "checkout", "-q", "main"], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sizes", nargs="*", type=int, default=[1000, 10000])
    arguments = parser.parse_args()
    kinds = kernel_kinds()
    vocabularies = kernel_vocabularies(kinds)
    for count in arguments.sizes:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build(root, count)
            started = time.perf_counter()
            deleted = deleted_files(root)
            logged = time.perf_counter()
            present = frozenset(path.relative_to(root).as_posix() for path in (root / "backlog").glob("*.md"))
            wanted = frozenset(item_uuid(number) for number in range(0, count - 1, max(1, count // 10)))
            retired = _retired_summaries(RepositoryFiles(root, present), kinds, vocabularies, deleted, wanted)
            found = time.perf_counter()
            print(
                f"{count:>7} commits, {len(deleted):>6} deletions: git log {logged - started:6.2f}s; "
                f"finding {len(retired)} named documents among them {found - logged:6.2f}s"
            )


if __name__ == "__main__":
    main()
