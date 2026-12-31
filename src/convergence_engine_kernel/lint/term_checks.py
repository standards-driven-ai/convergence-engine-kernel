"""Pure checks for the terms an engine overrides (decision:2026-11-26-document-kinds-are-extended-by-declaration § Terms).

The kernel's `registry:terms` marks each term overridable or not. An engine overrides one with a row of its own
`registries/terms.md` whose Overrides column names the kernel term; that row is the override's only home. A term's
phrase is its slug read as words (`the-individual` is "the individual").
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.markdown import table_rows

TERM_COLUMN = "Term"
OVERRIDABLE_COLUMN = "Overridable"
OVERRIDES_COLUMN = "Overrides"
OVERRIDABLE = "yes"


@dataclass(frozen=True)
class TermOverride:
    term: str  # the engine's own term
    overridden: str  # the kernel term it replaces

    @property
    def phrase(self) -> str:
        return term_phrase(self.overridden)

    @property
    def replacement(self) -> str:
        return term_phrase(self.term)


def term_phrase(term: str) -> str:
    return term.replace("-", " ")


def _bare(cell: str) -> str:
    return cell.strip().strip("`").strip()


def overridable_terms(kernel_terms_body: str) -> dict[str, bool]:
    """Each kernel term, and whether an engine may override it."""
    return {
        _bare(row.get(TERM_COLUMN, "")): _bare(row.get(OVERRIDABLE_COLUMN, "")) == OVERRIDABLE
        for row in table_rows(kernel_terms_body)
        if _bare(row.get(TERM_COLUMN, ""))
    }


def declared_overrides(own_terms_body: str) -> list[TermOverride]:
    """The rows of an engine's own terms registry that name a kernel term under Overrides."""
    return [
        TermOverride(term=_bare(row[TERM_COLUMN]), overridden=_bare(row[OVERRIDES_COLUMN]))
        for row in table_rows(own_terms_body)
        if _bare(row.get(OVERRIDES_COLUMN, "")) and _bare(row.get(TERM_COLUMN, ""))
    ]


def check_overrides(
    path: str, overrides: Iterable[TermOverride], kernel_terms: dict[str, bool]
) -> tuple[list[Finding], list[TermOverride]]:
    """Each override names an overridable kernel term, once (TERM_OVERRIDABLE); the findings, and the overrides that hold."""
    findings: list[Finding] = []
    holding: list[TermOverride] = []
    seen: set[str] = set()
    for override in overrides:
        named = f"`{override.term}` overrides `{override.overridden}`"
        if override.overridden not in kernel_terms:
            findings.append(Finding("TERM_OVERRIDABLE", path, f"{named}, which is no kernel term"))
        elif not kernel_terms[override.overridden]:
            findings.append(Finding("TERM_OVERRIDABLE", path, f"{named}, which the kernel does not let an engine override"))
        elif override.overridden in seen:
            findings.append(Finding("TERM_OVERRIDABLE", path, f"`{override.overridden}` is overridden by more than one row"))
        else:
            seen.add(override.overridden)
            holding.append(override)
    return findings, holding


def check_overridden_phrases(path: str, text: str, overrides: Iterable[TermOverride]) -> list[Finding]:
    """Wherever an overridden term's phrase appears, name the engine's replacement (TERM_OVERRIDE)."""
    findings: list[Finding] = []
    for override in overrides:
        pattern = re.compile(rf"\b{re.escape(override.phrase)}\b", re.IGNORECASE)
        if not pattern.search(text):
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line):
                findings.append(
                    Finding(
                        "TERM_OVERRIDE",
                        f"{path}:{line_number}",
                        f'"{override.phrase}" is overridden here by `{override.term}`; say "{override.replacement}"',
                    )
                )
    return findings
