"""How a relationship field is named (pattern:relationship-field-names): a verb phrase and the kind it points to.

A `references` field is named `{verb phrase}_{plural of the kind}` and a `reference` field
`{verb phrase}_{the kind}`, the field naming that one kind in `reference_kinds`; the names that predate the form are kept.
A document cites another without changing it in `cites_{plural of the cited kind}`.
"""

import re
from collections.abc import Mapping
from functools import cache
from typing import Any

from convergence_engine_kernel.kernel_data import kernel_data_root, read_vocabulary
from convergence_engine_kernel.yaml_loading import load_yaml

CITES_PREFIX = "cites_"
REFERENCE_TYPES = frozenset({"reference", "references"})
KEPT_NAMES_VOCABULARY = "kept-relationship-field-names"  # registry:kept-relationship-field-names, read where a name is judged
_VERB_PHRASE = r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*"
_ENDS_IN_SIBILANT = re.compile(r"(?:s|x|z|ch|sh)$")
_ENDS_IN_CONSONANT_Y = re.compile(r"[^aeiou]y$")
# English words whose plural no rule gives: Latin and Greek forms, -f and -fe words, the old -en and vowel-change
# plurals, those ending in a consonant and -o that take -es, and words the same in both numbers.
IRREGULAR_PLURALS = {
    **{word: word[:-2] + "a" for word in ("criterion", "phenomenon")},
    **{word: word[:-2] + "a" for word in ("datum", "medium", "curriculum", "memorandum", "stratum")},
    **{word: word[:-2] + "es" for word in ("analysis", "basis", "crisis", "diagnosis", "hypothesis", "parenthesis", "synopsis", "thesis")},
    **{word: word[:-1] + "ces" for word in ("appendix", "matrix", "vertex", "index")},
    **{word: word[:-2] + "i" for word in ("cactus", "fungus", "nucleus", "radius", "stimulus", "syllabus")},
    **{word: word[:-1] + "ves" for word in ("calf", "half", "leaf", "loaf", "self", "shelf", "thief", "wolf")},
    **{word: word[:-2] + "ves" for word in ("knife", "life", "wife")},
    **{word: word + "es" for word in ("echo", "hero", "potato", "tomato", "veto")},
    **{word: word + "zes" for word in ("quiz",)},
    "child": "children",
    "foot": "feet",
    "goose": "geese",
    "man": "men",
    "mouse": "mice",
    "ox": "oxen",
    "person": "people",
    "tooth": "teeth",
    "woman": "women",
    **{word: word for word in ("aircraft", "deer", "fish", "means", "news", "series", "sheep", "species")},
}


def english_plural(word: str) -> str:
    """A word's English plural: an irregular form where English has one, else -y after a consonant to -ies, a sibilant
    ending (-s, -x, -z, -ch, -sh) plus -es, and -s otherwise."""
    if word in IRREGULAR_PLURALS:
        return IRREGULAR_PLURALS[word]
    if _ENDS_IN_CONSONANT_Y.search(word):
        return word[:-1] + "ies"
    if _ENDS_IN_SIBILANT.search(word):
        return word + "es"
    return word + "s"


def kind_plural(kind_name: str, declared_plurals: Mapping[str, str] | None = None) -> str:
    """A kind name in the plural: the `plural` its declaration gives, else its last word in the English plural
    (`registry` → `registries`, `backlog_item` → `backlog_items`, `acceptance_criterion` → `acceptance_criteria`)."""
    plurals = kernel_plurals() if declared_plurals is None else declared_plurals
    if kind_name in plurals:
        return plurals[kind_name]
    head, _, last = kind_name.rpartition("_")
    return f"{head}_{english_plural(last)}" if head else english_plural(last)


def declared_plurals(raw_kinds: Any) -> dict[str, str]:
    """The `plural` each kind in a parsed declaration gives, by kind name."""
    kinds = raw_kinds if isinstance(raw_kinds, list) else []
    return {kind["name"]: kind["plural"] for kind in kinds if isinstance(kind, dict) and isinstance(kind.get("plural"), str)}


@cache
def kernel_plurals() -> dict[str, str]:
    """The plurals the kernel's own kinds declare."""
    raw = load_yaml((kernel_data_root() / "document-kinds.yaml").read_text(encoding="utf-8")) or {}
    return declared_plurals(raw.get("kinds"))


def cites_field(kind_name: str, plurals: Mapping[str, str] | None = None) -> str:
    """The field a document cites documents of this kind in, without changing them."""
    return CITES_PREFIX + kind_plural(kind_name, plurals)


@cache
def kept_relationship_field_names() -> frozenset[str]:
    """The relationship fields declared before the naming form, kept rather than renamed."""
    return read_vocabulary(KEPT_NAMES_VOCABULARY)


def relationship_field_name_problem(
    field_name: str, field_type: str, reference_kinds: tuple[str, ...], plurals: Mapping[str, str] | None = None
) -> str | None:
    """Why a declared reference field's name does not follow the naming form; None when it does, or it is no reference
    field, or its name is one the form keeps."""
    if field_type not in REFERENCE_TYPES or field_name in kept_relationship_field_names():
        return None
    if len(reference_kinds) != 1:
        return (
            "a relationship field names the one kind it points to in `reference_kinds`, and is named for it "
            "(pattern:relationship-field-names)"
        )
    target = reference_kinds[0]
    ending = kind_plural(target, plurals) if field_type == "references" else target
    if not re.fullmatch(rf"{_VERB_PHRASE}_{re.escape(ending)}", field_name):
        return (
            f"a {field_type} field pointing to {target} is named as a verb phrase and `{ending}`, such as `cites_{ending}` "
            "(pattern:relationship-field-names)"
        )
    return None
