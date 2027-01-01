"""How long engine-lint takes on a synthetic repository of many records, with each YAML loader.

    uv run --frozen python benchmarks/lint_at_scale.py 10000 100000

Each size gets a fresh repository of that many Decisions (every tenth extends the one before it) and their index,
under a temporary directory, linted once with the pure-Python loader and once with libyaml's C loader.
"""

import argparse
import tempfile
import time
import uuid
from pathlib import Path

from convergence_engine_kernel import yaml_loading
from convergence_engine_kernel.lint.config import read_config
from convergence_engine_kernel.lint.runner import lint_repository
from convergence_engine_kernel.record_kinds import kernel_kinds
from convergence_engine_kernel.vocabularies import kernel_vocabularies

SECTIONS = (
    "\n## Challenge Statement\n\nWhy.\n\n## Decision\n\nWhat.\n\n## Rationale\n\nBecause.\n\n**When to revisit:** never.\n\n"
    "## Options Considered\n\n### One (chosen)\n\n## Consequences\n\nSome.\n"
)
CONFIG = (
    "governed_dirs: [decisions]\nindex_registries:\n  decisions/registry.md: decision\nscanned_suffixes: ['.md']\nexcluded_dirs: ['.git']\n"
)


def record_uuid(number: int) -> str:
    return str(uuid.UUID(int=number + 1, version=4))


def write_repository(root: Path, count: int) -> None:
    (root / "decisions/2026/11").mkdir(parents=True)
    (root / ".engine-configuration/engine-managed").mkdir(parents=True)
    (root / ".engine-configuration/engine-managed/lint.yaml").write_text(CONFIG)
    rows = []
    for number in range(count):
        slug, title = f"2026-11-25-synthetic-record-{number}", f"Synthetic record {number}"
        extends = ""
        if number % 10 == 0 and number:
            earlier = f'{{record_kind: decision, record_uuid: {record_uuid(number - 1)}, record_title: "Synthetic record {number - 1}"}}'
            extends = f"extends: [{earlier}]\n"
        front = (
            f'decision_uuid: {record_uuid(number)}\ndecision_slug: {slug}\ntitle: "{title}"\nscope: repository\ndecided_on: 2026-11-25\n'
            f"concerns: [decision-records]\n{extends}"
        )
        (root / "decisions/2026/11" / f"{slug}.md").write_text(f"---\n{front}---\n\n# {title}\n{SECTIONS}")
        rows.append(f"| `decision:{slug}` | {title} |")
    header = f'---\nregistry_uuid: {record_uuid(10**9)}\nregistry_slug: decisions\ntitle: "Decision Registry"\nstanding: active\n---\n\n'
    table = "# Decision Registry\n\nAll.\n\n| Decision | Title |\n| --- | --- |\n" + "\n".join(rows) + "\n"
    (root / "decisions" / "registry.md").write_text(header + table)


def timed_lint(root: Path, loader: object) -> tuple[float, int]:
    yaml_loading.load_yaml.__defaults__ = (loader,)
    kinds = kernel_kinds()
    started = time.perf_counter()
    findings = lint_repository(root, read_config(root, kinds), kernel_vocabularies(kinds), None, kinds)
    return time.perf_counter() - started, len(findings)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("counts", nargs="+", type=int, help="record counts to measure")
    arguments = parser.parse_args()
    loaders = {"pure-Python": yaml_loading.PURE_PYTHON_LOADER, "libyaml C": yaml_loading.C_LOADER}
    for count in arguments.counts:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_repository(root, count)
            for name, loader in loaders.items():
                if loader is None:
                    print(f"{count:>7} records  {name:<11}  not available")
                    continue
                seconds, findings = timed_lint(root, loader)
                print(f"{count:>7} records  {name:<11}  {seconds:7.2f} s  {findings} finding(s)")


if __name__ == "__main__":
    main()
