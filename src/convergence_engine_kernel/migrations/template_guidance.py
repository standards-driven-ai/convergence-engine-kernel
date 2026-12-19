"""Copied record templates carry the pinned kernel's guidance.

The scaffold copies the kernel's record templates into a repository's `templates/records/` for its readers; `engine-record`
renders from the pinned kernel's own. A template's guidance is its front-matter lines starting `#`, which `engine-record`
drops from every record. The migration steps raise a copy's `record_schema_version` line, as they do any record's, but a
step is a pure function frozen when it is released, so it cannot follow the kernel's guidance as it changes. This does:
on each run of `engine-migrate`, a copy's guidance lines are replaced by the pinned kernel's, and nothing else in the copy
changes. The kernel keeps a template's guidance as the last lines of its front matter, so they are written there.
"""

from pathlib import PurePosixPath

from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.kernel_data import RECORD_TEMPLATES, kernel_data_root

TEMPLATE_GUIDANCE_REFRESH = "template-guidance-refresh"


def kernel_template_names() -> frozenset[str]:
    """The names of the pinned kernel's record templates."""
    return frozenset(path.name for path in (kernel_data_root() / RECORD_TEMPLATES).glob("*.template.md") if path.is_file())


def copied_template_paths(paths: list[str], template_names: frozenset[str]) -> list[str]:
    """The repository paths that hold a copy of a kernel record template: its name, directly in the root's `templates/records/`."""
    return sorted(
        path for path in paths if str(PurePosixPath(path).parent) == RECORD_TEMPLATES and PurePosixPath(path).name in template_names
    )


def _is_guidance(line: str) -> bool:
    return line.startswith("#")


def guidance_lines(template_text: str) -> list[str]:
    """A template's guidance: its front-matter lines starting `#`, in order."""
    front_matter = split_front_matter(template_text).front_matter_text
    return [] if front_matter is None else [line for line in front_matter.splitlines() if _is_guidance(line)]


def with_kernel_guidance(copy_text: str, kernel_text: str) -> str:
    """The copy with its guidance replaced by the kernel's, written as the last lines of its front matter; the rest kept."""
    split = split_front_matter(copy_text)
    if split.front_matter_text is None:
        return copy_text
    kept = [line for line in split.front_matter_text.splitlines(keepends=True) if not _is_guidance(line)]
    guidance = [f"{line}\n" for line in guidance_lines(kernel_text)]
    return "---\n" + "".join(kept + guidance) + "---\n" + split.body


def guidance_is_current(copy_text: str, kernel_text: str) -> bool:
    """Whether the copy's guidance already is the kernel's, so a refresh would change nothing."""
    return with_kernel_guidance(copy_text, kernel_text) == copy_text
