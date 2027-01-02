"""The titles a document has held, read from its file's history: a sealed record's copy of a title is the title when it was
written, so it stays valid after the document is retitled (`artifact-types/registry.md` § The Document Header, rule 6)."""

import re
import subprocess
from pathlib import Path

from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

_TITLE_LINE = re.compile(r"^[-+ ]title:[ \t]*(?P<value>.+)$", re.MULTILINE)


def titles_in_patch(patch: str) -> frozenset[str]:
    """Every title a patch's added, removed or context lines hold. Pure."""
    titles = set()
    for match in _TITLE_LINE.finditer(patch):
        try:
            value = load_yaml(match.group("value"))
        except YAMLError:
            continue
        if isinstance(value, str):
            titles.add(value)
    return frozenset(titles)


def former_titles(root: Path, path: str) -> frozenset[str]:
    """Every title the file at `path` has held across its history, renames followed; empty outside git or with no history."""
    completed = subprocess.run(
        ["git", "-C", str(root), "log", "--follow", "--format=", "-p", "-U0", "-G^title:", "--", path],
        capture_output=True,
        text=True,
        check=False,
    )
    return titles_in_patch(completed.stdout) if completed.returncode == 0 else frozenset()
