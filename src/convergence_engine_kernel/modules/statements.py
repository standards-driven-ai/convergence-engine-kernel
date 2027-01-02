"""Statement identifiers in a standard module's text: which statements a standard module defines, which it cites, and what changed.

Pure. Every statement of a shared standard carries a permanent identifier made of words, written `{module_slug}#{words}`
in backticks, never renamed or reused. A statement is defined where a Markdown line starts (after an optional list
marker) with its standard module's own identifier; every other identifier in backticks is a citation. A statement whose meaning
moves past its identifier is retired (`retired_statements` in the manifest) and a new one added.
"""

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from convergence_engine_kernel.document_kinds import SLUG_WORD
from convergence_engine_kernel.markdown import lines_outside_fences

STATEMENT_TOKEN = re.compile(rf"`(?P<module_slug>{SLUG_WORD})#(?P<words>{SLUG_WORD})`")
_DEFINITION = re.compile(rf"^\s*(?:[-*+]\s+|\d+[.)]\s+)?`(?P<module_slug>{SLUG_WORD})#(?P<words>{SLUG_WORD})`")
_BLOCK_END = re.compile(r"^\s*(?:#|[-*+]\s|\d+[.)]\s|$)")
MARKDOWN_SUFFIX = ".md"


@dataclass(frozen=True)
class Citation:
    module_slug: str
    words: str
    path: str  # the module-relative file it is in

    @property
    def identifier(self) -> str:
        return f"{self.module_slug}#{self.words}"


@dataclass(frozen=True)
class ModuleStatements:
    """What one standard module's Markdown defines and cites."""

    module_slug: str
    defined: Mapping[str, str]  # words -> the statement's text
    citations: tuple[Citation, ...]
    defined_twice: tuple[str, ...] = field(default=())  # words defined more than once


def _statement_text(lines: Sequence[str], start: int) -> str:
    """The defining line and the lines that continue it, up to a blank line, a heading or the next list item."""
    taken = [lines[start].strip()]
    for line in lines[start + 1 :]:
        if _BLOCK_END.match(line):
            break
        taken.append(line.strip())
    return " ".join(taken)


def read_statements(module_slug: str, files: Mapping[str, str]) -> ModuleStatements:
    """The statements a standard module defines and cites, from its Markdown files (module-relative path -> text)."""
    defined: dict[str, str] = {}
    twice: list[str] = []
    citations: list[Citation] = []
    for path in sorted(files):
        if not path.endswith(MARKDOWN_SUFFIX):
            continue
        lines = list(lines_outside_fences(files[path]))
        for position, line in enumerate(lines):
            definition = _DEFINITION.match(line)
            defining = definition is not None and definition.group("module_slug") == module_slug
            if defining and definition is not None:
                words = definition.group("words")
                if words in defined:
                    twice.append(words)
                defined[words] = _statement_text(lines, position)
            for match in STATEMENT_TOKEN.finditer(line):
                if defining and definition is not None and match.start() == line.index("`"):
                    continue
                citations.append(Citation(match.group("module_slug"), match.group("words"), path))
    return ModuleStatements(module_slug, defined, tuple(citations), tuple(sorted(set(twice))))


def markdown_texts(files: Mapping[str, bytes]) -> dict[str, str]:
    """A standard module's Markdown files as text, from its files by module-relative path."""
    return {path: content.decode("utf-8", errors="replace") for path, content in files.items() if path.endswith(MARKDOWN_SUFFIX)}


@dataclass(frozen=True)
class LockedStatements:
    """One standard module in a lock: its statements, what it retired, and the state it is locked at (for messages)."""

    statements: ModuleStatements
    retired: frozenset[str]
    state: str  # its rev, or its commit
    unapplied: Mapping[str, str] = field(default_factory=dict)  # words defined only in conditional parts not applied -> facet instance


def citation_problems(locked: Iterable[LockedStatements]) -> list[str]:
    """Every statement identifier a locked standard module cites that does not resolve inside the lock or is retired. Each names
    the citing standard module, the identifier and both states."""
    by_slug = {entry.statements.module_slug: entry for entry in locked}
    problems = []
    for citing in sorted(by_slug.values(), key=lambda entry: entry.statements.module_slug):
        where = f"{citing.statements.module_slug} at {citing.state}"
        for citation in sorted(set(citing.statements.citations), key=lambda citation: (citation.identifier, citation.path)):
            cited = by_slug.get(citation.module_slug)
            if cited is None:
                problems.append(
                    f"{where} cites {citation.identifier} ({citation.path}), but no standard module {citation.module_slug} is in the lock"
                )
            elif citation.words in cited.retired:
                problems.append(f"{where} cites {citation.identifier}, which {citation.module_slug} at {cited.state} has retired")
            elif citation.words in cited.unapplied:
                problems.append(
                    f"{where} cites {citation.identifier}, which {citation.module_slug} at {cited.state} defines only in a conditional "
                    f"part for the facet instance {cited.unapplied[citation.words]}, not in force here"
                )
            elif citation.words not in cited.statements.defined:
                problems.append(f"{where} cites {citation.identifier}, which {citation.module_slug} at {cited.state} does not define")
    return problems


@dataclass(frozen=True)
class AlteredStatement:
    identifier: str
    change: str  # `changed`, `appeared` or `went`


def altered_statements(before: ModuleStatements, after: ModuleStatements) -> list[AlteredStatement]:
    """Every statement whose text changed, appeared or went between two states of one standard module."""
    altered = []
    for words in sorted(set(before.defined) | set(after.defined)):
        identifier = f"{after.module_slug}#{words}"
        if words not in before.defined:
            altered.append(AlteredStatement(identifier, "appeared"))
        elif words not in after.defined:
            altered.append(AlteredStatement(identifier, "went"))
        elif before.defined[words] != after.defined[words]:
            altered.append(AlteredStatement(identifier, "changed"))
    return altered
