"""Time engine-context-retrieval on synthetic repositories of many records (task benchmark-context -- 10000 100000).

Each repository is a git repository of Decisions that cite one another by ID and by reference object, with prose drawn
from a fixed vocabulary. Reported per size: the cold build, the up-to-date check, a refresh after one and after a
hundred changed files, `cited-by` for one record (the literal token index), and a topic query.
"""

import random
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from convergence_engine_kernel.context_retrieval import relations
from convergence_engine_kernel.context_retrieval.index import open_current_index

WORDS = [
    "cache",
    "index",
    "record",
    "decision",
    "guardrail",
    "review",
    "change",
    "refresh",
    "token",
    "query",
    "section",
    "heading",
    "link",
    "citation",
    "scope",
]
SEED = 7


def document(number: int, total: int, rng: random.Random) -> str:
    cited = [rng.randrange(total) for _ in range(3)]
    prose = " ".join(rng.choice(WORDS) for _ in range(120))
    citations = " ".join(f"`decision:2026-01-01-d{c}`" for c in cited)
    return (
        f'---\ndecision_uuid: {number:08x}-0000-4000-8000-000000000000\ndecision_slug: 2026-01-01-d{number}\ntitle: "Decision {number}"\n'
        f"scope: {{scope_kind: repository-wide}}\ndecided_on: 2026-01-01\nconcerns: [efficiency]\ncites_decisions:\n"
        f"  - {{document_kind: decision, document_uuid: {cited[0]:08x}-0000-4000-8000-000000000000, "
        f'document_title: "Decision {cited[0]}"}}\n'
        f"---\n\n# Decision {number}\n\n## Decision\n\n{prose} {citations}\n\n## Rationale\n\n{prose[:200]}\n"
    )


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True)


def timed(action: Callable[[], object]) -> float:
    started = time.perf_counter()
    action()
    return time.perf_counter() - started


def measure(total: int) -> None:
    rng = random.Random(SEED)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "decisions/2026/01").mkdir(parents=True)
        for number in range(total):
            (root / "decisions/2026/01" / f"2026-01-01-d{number}.md").write_text(document(number, total, rng), encoding="utf-8")
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "-c", "user.name=b", "-c", "user.email=b@example.invalid", "commit", "-q", "-m", "records")

        def refresh() -> None:
            open_current_index(root).conn.close()

        cold = timed(refresh)
        check = timed(refresh)
        (root / "decisions/2026/01/2026-01-01-d0.md").write_text(document(0, total, rng) + "\nEdited.\n", encoding="utf-8")
        one = timed(refresh)
        for number in range(1, 101):
            (root / "decisions/2026/01" / f"2026-01-01-d{number}.md").write_text(
                document(number, total, rng) + "\nEdited.\n", encoding="utf-8"
            )
        hundred = timed(refresh)
        index = open_current_index(root)
        reader = relations.Reader(index.conn, index.catalog)
        target = relations.require_subject(reader, f"decision:2026-01-01-d{total // 2}")
        cited: list[str] = []
        cited_seconds = timed(lambda: cited.extend(relations.cited_by(reader, target).paths))
        topic_seconds = timed(lambda: relations.topic(reader, "cache eviction refresh"))
        index.conn.close()
        print(
            f"{total}\tcold {cold:.1f} s\tcheck {check:.2f} s\trefresh 1 {one:.2f} s\trefresh 100 {hundred:.2f} s\t"
            f"cited-by {cited_seconds:.2f} s ({len(cited)} files)\ttopic {topic_seconds:.2f} s"
        )


def main(argv: list[str]) -> int:
    for total in [int(argument) for argument in argv] or [1000, 10000]:
        measure(total)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
