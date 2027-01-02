"""Pure checks that keep the graph of document citations whole, so `engine-context-retrieval` can follow every relation.

- A document cites another by its current name: a citation of a renamed document's former name resolves only through
  history, so a search for the current ID misses it (`REF_FORMER_NAME`, blocking).
- A sentence in a document that states a relation to another document (it supersedes, revises, extends, enforces it, is
  governed by it…) has a typed field carrying the pair; a relation stated only in prose is invisible to `governs` and
  `trace` (`RELATION_IN_PROSE`, a warning). A relation the document's kind declares in `governed_by` holds for every
 document of the kind and is never reported.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass

from convergence_engine_kernel.front_matter import split_front_matter
from convergence_engine_kernel.lint.checks import DocumentSummary
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.lint.text_checks import CitationIndex
from convergence_engine_kernel.markdown import numbered_lines_outside_fences

CitedId = tuple[str, str]  # (cited_as, slug)
# The field of a document whose body is written from the document it names (`engine-review write-reviewers`).
COPIES_ITS_TEXT_FROM = "applies_guardrail"

# Words that state a relation a typed field can carry: a later record's relation to an earlier one, governance, what a
# guardrail enforces, and what a consideration builds on.
RELATION_WORDS = re.compile(
    r"\b(supersed(?:e|es|ed)|revis(?:e|es|ed)|extend(?:s|ed)?|retir(?:e|es|ed)|carri(?:es|ed) forward|governed by|"
    r"enforc(?:e|es|ed)|implement(?:s|ed)?|builds? on|built on)\b",
    re.IGNORECASE,
)
_SENTENCE_END = re.compile(r"(?<=[.;:!?])\s+(?=[A-Z`(*])")
RELATION_WINDOW_WORDS = 6
_BACKTICKED_SPAN = re.compile(r"`[^`]*`")


def check_former_names(path: str, text: str, index: CitationIndex, renamed: Mapping[CitedId, CitedId]) -> list[Finding]:
    """Every citation in a document of a renamed document's former name, naming the current one."""
    findings: list[Finding] = []
    pattern = index.pattern()
    for line_number, line in numbered_lines_outside_fences(text):
        for match in pattern.finditer(line):
            cited = (match.group(1), match.group(2))
            current = renamed.get(cited)
            if current is not None and cited not in index.current:
                findings.append(
                    Finding(
                        "REF_FORMER_NAME",
                        f"{path}:{line_number}",
                        f"`{cited[0]}:{cited[1]}` is a former name of `{current[0]}:{current[1]}`; cite it by its current name",
                    )
                )
    return findings


@dataclass(frozen=True)
class RelationContext:
    """What decides whether a prose relation is already typed: each cited document's UUID and the kind's declared governance."""

    uuid_of: Mapping[CitedId, str]
    kind_governed_by: Mapping[str, frozenset[str]]  # kind name -> the document IDs its declaration's `governed_by` names


def _names_closely(masked: str, relation_end: int, citation_start: int) -> bool:
    """The citation follows the relation word within a few words, as in "it revises `decision:x`": a citation further
    away, or before the word, is the source of a sentence rather than the other end of its relation."""
    between = masked[relation_end:citation_start]
    return relation_end <= citation_start and len(between.split()) <= RELATION_WINDOW_WORDS


def _sentences(line: str) -> list[str]:
    return [sentence for sentence in _SENTENCE_END.split(line) if sentence.strip()]


def check_relations_in_prose(summary: DocumentSummary, text: str, index: CitationIndex, context: RelationContext) -> list[Finding]:
    """Each sentence of a document's body that states a relation to a document no typed field of it names. A reviewer's
    agent definition is skipped: its body is its guardrail's text, whose relations the guardrail's own fields carry."""
    if any(reference.field == COPIES_ITS_TEXT_FROM for reference in summary.references):
        return []
    typed = {reference.document_uuid for reference in summary.references}
    declared = context.kind_governed_by.get(summary.kind_name, frozenset())
    own = (summary.cited_as, summary.slug)
    pattern = index.pattern()
    body = split_front_matter(text).body
    offset = text.count("\n", 0, len(text) - len(body)) if body else 0
    findings: list[Finding] = []
    for line_number, line in numbered_lines_outside_fences(body):
        if line.lstrip().startswith(("#", "|")):
            continue  # a heading names, and a table row lists; neither states a relation
        for sentence in _sentences(line):
            masked = _BACKTICKED_SPAN.sub(lambda span: " " * len(span.group(0)), sentence)
            relations = list(RELATION_WORDS.finditer(masked))
            for match in pattern.finditer(sentence):
                relation = next((r for r in relations if _names_closely(masked, r.end(), match.start())), None)
                cited = (match.group(1), match.group(2))
                cited_uuid = context.uuid_of.get(cited)
                if relation is None or cited == own or cited_uuid is None or cited_uuid in typed:
                    continue
                if f"{cited[0]}:{cited[1]}" in declared:
                    continue
                findings.append(
                    Finding(
                        "RELATION_IN_PROSE",
                        f"{summary.path}:{line_number + offset}",
                        f'"{relation.group(0)}" `{cited[0]}:{cited[1]}` is stated only in prose; '
                        "add the document to the typed field named for the relation (a relation field, `governed_by` or `enforces`)",
                    )
                )
    return findings
