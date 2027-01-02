"""Vocabularies that standard modules and engines add to, such as the pattern types: the kernel's values, then each selected
standard module's, each held standard module's and the repository's own registry of the same slug, read as one set. A value is declared
in one place only, so two definitions of one type can never drift (guideline:document-kind-standard § Pattern Types).

Pure: takes the values each source declares and returns the merged set and any value declared twice.
"""

from collections.abc import Sequence
from dataclasses import dataclass

# The vocabularies a standard module or an engine may add values to; every other vocabulary has one home.
EXTENSIBLE_VOCABULARIES = frozenset({"pattern-types"})


@dataclass(frozen=True)
class VocabularyAddition:
    label: str  # where the values were read, for messages
    values: frozenset[str]


@dataclass(frozen=True)
class RepeatedValue:
    label: str  # the source that declared the value a second time
    message: str


def merged_vocabulary(registry_slug: str, additions: Sequence[VocabularyAddition]) -> tuple[frozenset[str], list[RepeatedValue]]:
    """Every value the additions declare, and each value a second source declared again; the first declaration is kept."""
    declared_by: dict[str, str] = {}
    problems = []
    for addition in additions:
        for value in sorted(addition.values):
            if value in declared_by:
                message = f"registry:{registry_slug} value `{value}` is declared by both {declared_by[value]} and {addition.label}"
                problems.append(RepeatedValue(addition.label, message))
            else:
                declared_by[value] = addition.label
    return frozenset(declared_by), problems
