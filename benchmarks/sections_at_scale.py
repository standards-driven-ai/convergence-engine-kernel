"""Time working out the sections each commit altered, on a synthetic history of many commits to many large standards.

    uv run --frozen python benchmarks/sections_at_scale.py 1000 2000 4000

Each size N gets a fresh repository of 60 guidelines of about 1,000 lines each (about 50 sections of four paragraphs),
written by `git fast-import` as N commits that each edit one to three guidelines in one to three sections, every
fiftieth adding or retitling a section, each naming a Change by trailer. Reported per size, each size in its own process
so its peak memory is its own:

- the full build: the one `git log -p` of every Markdown patch, the sections worked out from it (`section_rows`), and
  `engine-context-retrieval`'s whole cold index, which includes them;
- an incremental refresh after ten more commits: the sections of those commits alone, and the index's refresh;
- the process's peak resident memory, and the rows written.
"""

import random
import resource
import subprocess
import sys
import tempfile
import time
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

from convergence_engine_kernel.context_retrieval import git_state
from convergence_engine_kernel.context_retrieval.commit_sections import section_rows
from convergence_engine_kernel.context_retrieval.index import open_current_index

STANDARDS = 60
SECTIONS = 50
PARAGRAPHS = 4
LATER_COMMITS = 10
SEED = 11
WORDS = ("record", "change", "section", "citation", "version", "index", "standard", "review", "scope", "heading")
AUTHOR = "bench <bench@example.invalid>"


def _paragraph(rng: random.Random) -> str:
    return " ".join(rng.choice(WORDS) for _ in range(rng.randrange(30, 60)))


def _standard(number: int, rng: random.Random) -> list[str]:
    lines = [
        "---",
        f"guideline_uuid: {uuid.UUID(int=number + 1, version=4)}",
        f"guideline_slug: g{number}",
        f'title: "Guideline {number}"',
        "document_schema_version: 4",
        "standing: active",
        "---",
        "",
        f"# Guideline {number}",
        "",
        _paragraph(rng),
    ]
    for section in range(SECTIONS):
        lines += ["", f"## Section {section}", ""]
        for _ in range(PARAGRAPHS):
            lines += [f"{1 + _}. {_paragraph(rng)}", ""]
    return lines


def _section_starts(lines: list[str]) -> list[int]:
    return [index for index, line in enumerate(lines) if line.startswith("## ")]


def _edit(lines: list[str], rng: random.Random, commit: int) -> None:
    """Alter one to three sections; every fiftieth commit also adds a section or retitles one."""
    starts = _section_starts(lines)
    for _ in range(rng.randrange(1, 4)):
        start = rng.choice(starts)
        body = [index for index in range(start + 1, start + 2 * PARAGRAPHS + 1) if index < len(lines) and lines[index]]
        if body:
            lines[rng.choice(body)] = f"1. {_paragraph(rng)}"
    if commit % 50 == 0:
        start = rng.choice(starts)
        if commit % 100 == 0:
            lines[start] = f"## Section r{commit}"
        else:
            lines[start:start] = [f"## Section a{commit}", "", f"1. {_paragraph(rng)}", ""]


def _data(text: str) -> bytes:
    raw = text.encode("utf-8")
    return b"data %d\n" % len(raw) + raw + b"\n"


def history_stream(standards: list[list[str]], first: int, count: int, rng: random.Random, parent: bool) -> Iterator[bytes]:
    """A `git fast-import` stream of `count` commits on main, numbered from `first`, one commit at a time, so the
    benchmark's own memory stays small; the first commit adds every standard."""
    for commit in range(first, first + count):
        if commit == 0:
            touched = list(range(len(standards)))
        else:
            touched = rng.sample(range(len(standards)), rng.randrange(1, 4))
            for number in touched:
                _edit(standards[number], rng, commit)
        message = f"Commit {commit}\n\nChange-UUID: {uuid.UUID(int=commit % 400 + 1, version=7)}\n"
        parts = [b"commit refs/heads/main\n", f"committer {AUTHOR} {1_700_000_000 + commit} +0000\n".encode(), _data(message)]
        if commit == first and parent:
            parts.append(b"from refs/heads/main^0\n")
        for number in touched:
            parts.append(f"M 100644 inline guidelines/g{number}.md\n".encode())
            parts.append(_data("\n".join(standards[number]) + "\n"))
        yield b"".join(parts)


def fast_import(root: Path, stream: Iterator[bytes]) -> None:
    importer = subprocess.Popen(["git", "-C", str(root), "fast-import", "--quiet"], stdin=subprocess.PIPE)
    assert importer.stdin is not None
    for chunk in stream:
        importer.stdin.write(chunk)
    importer.stdin.close()
    if importer.wait() != 0:
        raise RuntimeError("git fast-import failed")


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True)


def timed[Result](action: Callable[[], Result]) -> tuple[float, Result]:
    started = time.perf_counter()
    result = action()
    return time.perf_counter() - started, result


def _peak_megabytes() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024


def measure(total: int) -> None:
    rng = random.Random(SEED)
    standards = [_standard(number, rng) for number in range(STANDARDS)]
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        git(root, "init", "-q", "-b", "main")
        fast_import(root, history_stream(standards, 0, total, rng, parent=False))
        git(root, "checkout", "-q", "-f", "main")
        head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
        size = sum(len("\n".join(lines)) for lines in standards) // STANDARDS

        patch_seconds, _ = timed(lambda: git_state.markdown_patches(root, head, None))
        full_seconds, rows = timed(lambda: section_rows(root, head, None))
        full_memory = _peak_megabytes()
        cold_seconds, index = timed(lambda: open_current_index(root, find_pinned_kernel=False))
        index.conn.close()

        fast_import(root, history_stream(standards, total, LATER_COMMITS, rng, parent=True))
        git(root, "checkout", "-q", "-f", "main")
        later_seconds, later_rows = timed(lambda: section_rows(root, "HEAD", head))
        refresh_seconds, index = timed(lambda: open_current_index(root, find_pinned_kernel=False))
        index.conn.close()
        print(
            f"{total} commits\tstandards {STANDARDS} x ~{size // 1000} kB\tgit log -p {patch_seconds:.1f} s\t"
            f"sections {full_seconds:.1f} s ({len(rows)} rows)\tcold index {cold_seconds:.1f} s\t"
            f"+{LATER_COMMITS}: sections {later_seconds:.2f} s ({len(later_rows)} rows), index {refresh_seconds:.2f} s\t"
            f"peak {full_memory:.0f} MB",
            flush=True,
        )


def main(argv: list[str]) -> int:
    if argv[:1] == ["--one"]:
        measure(int(argv[1]))
        return 0
    for total in [int(argument) for argument in argv] or [1000, 2000, 4000]:
        subprocess.run([sys.executable, __file__, "--one", str(total)], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
