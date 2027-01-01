"""A source is never edited once saved (`artifact-types/registry.md` § Source;
`decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources`).

What a source holds after its header is what was received, so its text there must equal the text of the commit that first
added the file. The header is left to the tools, which migrate it with its kind and keep its reference titles. A source not
yet committed has not been saved, and outside git nothing can be compared. Effect: reads the working tree and git.
"""

from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.document_kinds import SOURCE_KIND
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.lint.findings import Finding

if TYPE_CHECKING:
    from convergence_engine_kernel.lint.checks import DocumentSummary


def received_text_changed(saved_text: str, current_text: str) -> bool:
    """Whether the text after the header differs between the source as saved and as it stands. Pure."""
    return split_front_matter(saved_text).body != split_front_matter(current_text).body


def saving_commit(root: Path, path: str) -> str | None:
    """The commit that first added the file at `path`; None outside git or while it is uncommitted. Effect: reads git."""
    status, output = git.run_status(root, "log", "--diff-filter=A", "--format=%H", "--", path)
    commits = output.split()
    return commits[-1] if status == 0 and commits else None


def check_sources_unedited(root: Path, summaries: Iterable[DocumentSummary]) -> list[Finding]:
    """`SOURCE_UNEDITED`: every committed source holds, after its header, the text it was saved with."""
    findings = []
    for summary in summaries:
        if summary.kind_name != SOURCE_KIND:
            continue
        commit = saving_commit(root, summary.path)
        if commit is None:
            continue
        saved = git.read_objects(root, [f"{commit}:{summary.path}"]).get(f"{commit}:{summary.path}")
        current = (root / summary.path).read_text(encoding="utf-8")
        if saved is not None and received_text_changed(saved, current):
            findings.append(
                Finding(
                    "SOURCE_UNEDITED",
                    summary.path,
                    f"its text after the header differs from what commit {commit[:12]} saved: a source is never edited; "
                    "what was received since is a new source",
                )
            )
    return findings
