"""What `engine-context-retrieval --for-model-run-check` withholds: a workspace source, which no model-run check reads
(artifact-types/registry.md § Source; `source_privacy`).

A reviewer the review battery runs calls the tool with the flag, the only form its harness permits, so what it is given
never carries a workspace source's text. The reader leaves every workspace source out of its answers, a subject named
included; and, whatever an answer was built from (a document's text, its versions, a commit's patch, a diff), one that
still holds a line of a workspace source's received text, or names one for `read`, is refused whole. `run-sql`, which
reads the index's words, is refused wherever a workspace source is held.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from convergence_engine_kernel.source_privacy import answer_lines, is_workspace_source, received_lines

MODEL_RUN_CHECK_OPTION = "--for-model-run-check"
SQL_COMMAND = "run-sql"
NAMING_COMMANDS = frozenset({"read"})  # a command whose answer names only what it gives the text of


@dataclass(frozen=True, slots=True)
class WithheldSource:
    path: str
    received: frozenset[str]  # its received lines, as `source_privacy.received_lines` gives them


def withheld_sources(root: Path, source_paths: Iterable[str], in_workspace: bool) -> tuple[WithheldSource, ...]:
    """The workspace sources among the index's sources, each with its received lines. Effect: reads each source's file."""
    withheld = []
    for path in sorted(source_paths):
        file = root / path
        text = file.read_text(encoding="utf-8") if file.is_file() else None
        if is_workspace_source(text, in_workspace):
            assert text is not None  # a workspace source has a text
            withheld.append(WithheldSource(path, received_lines(text)))
    return tuple(withheld)


def refusal(command: str, answer: str, withheld: tuple[WithheldSource, ...]) -> str | None:
    """Why the answer may not go to a model-run check, or None when it may. Pure."""
    if not withheld:
        return None
    if command == SQL_COMMAND:
        return "run-sql reads the index's words, a workspace source's among them, so no model-run check runs it"
    lines = answer_lines(answer)
    offending = [source.path for source in withheld if source.received & lines or (command in NAMING_COMMANDS and source.path in answer)]
    if not offending:
        return None
    return (
        f"the answer holds the text of {len(offending)} workspace source(s) ({', '.join(offending)}), which no model-run check "
        "reads (artifact-types/registry.md § Source): ask for what you need without them"
    )
