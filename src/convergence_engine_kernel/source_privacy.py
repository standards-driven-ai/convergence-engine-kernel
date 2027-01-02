"""Which sources no model-run check may read (artifact-types/registry.md § Source;
decision:2027-01-02-a-source-is-marked-for-where-it-may-be-held-and-a-model-run-check-reads-a-workspace-source-only-where-its-model-is-cleared).

A workspace source is any source in a workspace, and a source marked for a workspace (`repository: workspace` or `group`)
wherever it sits. The review battery holds one apart from what it sends to reviewers and the closed-question service, and
`engine-context-retrieval --for-model-run-check` never answers with its text. Pure.
"""

import re

from convergence_engine_kernel.declarations import REPOSITORY_MARKING_FIELD, WORKSPACE_REPOSITORIES
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter

SOURCE_IDENTITY_FIELD = "source_uuid"  # a source is the document whose header names its source_uuid
_SOURCE_IDENTITY_LINE = re.compile(rf"^{SOURCE_IDENTITY_FIELD}:", re.MULTILINE)
# A received line shorter than this is too common to tell a source's text from any other (a rule, a bullet, "Yes").
QUOTED_LINE_MINIMUM = 4


def is_workspace_source(text: str | None, in_workspace: bool) -> bool:
    """Whether a file's text is a source no model-run check may read: any source in a workspace, and one marked for a
    workspace wherever it sits. A header naming `source_uuid` that cannot be read counts as one, so the check fails closed."""
    if text is None:
        return False
    front_matter = split_front_matter(text).front_matter_text
    if front_matter is None or not _SOURCE_IDENTITY_LINE.search(front_matter):
        return False
    fields = parse_front_matter(front_matter).fields
    if fields is None:
        return True
    if not isinstance(fields.get(SOURCE_IDENTITY_FIELD), str):
        return False
    return in_workspace or fields.get(REPOSITORY_MARKING_FIELD) in WORKSPACE_REPOSITORIES


def received_lines(text: str) -> frozenset[str]:
    """The lines of a source's text after its header, its title included, each stripped, long enough to be told apart."""
    body = split_front_matter(text).body
    return frozenset(line.strip() for line in body.splitlines() if len(line.strip()) >= QUOTED_LINE_MINIMUM)


def answer_lines(answer: str) -> frozenset[str]:
    """An answer's lines as a source's text could appear in them: stripped, and, where a line is a diff's, without its
    `+`, `-` or space marker too."""
    lines: set[str] = set()
    for line in answer.splitlines():
        lines.add(line.strip())
        if line[:1] in ("+", "-", " "):
            lines.add(line[1:].strip())
    return frozenset(lines)
