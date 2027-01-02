"""A source is sealed once it reaches the default branch (`artifact-types/registry.md` § Source;
`decision:2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-before-by-every-check-allowed-to-read-it`).

What a source holds after its header is what was received. It is checked on its branch, where it may still be edited, by
every check allowed to read it, and sealed once it reaches the default branch: from then its text there must equal the
text it held when it first reached the default branch's first-parent line. The header is left to the tools, which migrate
it with its kind and keep its reference titles. A source not yet on the default branch is not sealed, and outside git
nothing can be compared. Effect: reads the working tree and git.
"""

from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING

from convergence_engine_kernel.change_trailers import git
from convergence_engine_kernel.document_kinds import SOURCE_KIND
from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.versions.index import default_branch_ref

if TYPE_CHECKING:
    from convergence_engine_kernel.lint.checks import DocumentSummary


def received_text_changed(saved_text: str, current_text: str) -> bool:
    """Whether the text after the header differs between the source as saved and as it stands. Pure."""
    return split_front_matter(saved_text).body != split_front_matter(current_text).body


def check_sources_unedited(root: Path, summaries: Iterable[DocumentSummary]) -> list[Finding]:
    """`SOURCE_UNEDITED`: every source on the default branch holds, after its header, the text it first reached it with."""
    default_branch = default_branch_ref(root, None)
    findings = []
    for summary in summaries:
        if summary.kind_name != SOURCE_KIND:
            continue
        commit = git.sealing_commit(root, summary.path, default_branch)
        if commit is None:
            continue
        saved = git.read_objects(root, [f"{commit}:{summary.path}"]).get(f"{commit}:{summary.path}")
        current = (root / summary.path).read_text(encoding="utf-8")
        if saved is not None and received_text_changed(saved, current):
            findings.append(
                Finding(
                    "SOURCE_UNEDITED",
                    summary.path,
                    f"its text after the header differs from what it held when it reached the default branch at {commit[:12]}: "
                    "a source is never edited once merged; what was received since is a new source",
                )
            )
    return findings
