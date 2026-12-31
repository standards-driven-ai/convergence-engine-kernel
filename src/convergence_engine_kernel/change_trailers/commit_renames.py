"""The document slugs and headings a commit renames, read from git (`record_reshaping.commit_renames`)."""

from collections.abc import Iterable
from pathlib import Path

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.change_trailers.record_reshaping import CommitRenames, commit_renames


def read_commit_renames(root: Path, before: str, after: str, paths: Iterable[str]) -> CommitRenames:
    """The renames of the change from revision `before` to `after` (an empty `after` is the index), over the Markdown
    files among `paths` it changes."""
    markdown = sorted(path for path in paths if path.endswith(".md"))
    texts = git.read_objects(root, [name for path in markdown for name in (f"{before}:{path}", f"{after}:{path}")])
    return commit_renames(
        {path: texts[f"{before}:{path}"] for path in markdown if f"{before}:{path}" in texts},
        {path: texts[f"{after}:{path}"] for path in markdown if f"{after}:{path}" in texts},
    )
