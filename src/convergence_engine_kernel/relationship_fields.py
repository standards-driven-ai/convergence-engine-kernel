"""How a relationship field is named (pattern:relationship-field-names): a verb phrase and the kind it points to.

Pure. A `references` field is named `{verb phrase}_{plural of the kind}` and a `reference` field
`{verb phrase}_{the kind}`, the field naming that one kind in `reference_kinds`; the names that predate the form are kept.
A record cites another without changing it in `cites_{plural of the cited kind}`.
"""

import re

CITES_PREFIX = "cites_"
REFERENCE_TYPES = frozenset({"reference", "references"})
# The relationship fields declared before the naming form, kept rather than renamed
# (decision:2026-12-09-each-relationship-is-a-typed-header-field). A new field follows the form.
KEPT_RELATIONSHIP_FIELD_NAMES = frozenset(
    {
        "carries_forward",
        "cited_sources",
        "discovered_by_record",
        "earlier_pass",
        "enforces",
        "extends",
        "governed_by",
        "objects_to",
        "permitted_by",
        "principles",
        "principles_set_aside",
        "prior_work",
        "retires",
        "revises",
        "supersedes",
    }
)
_VERB_PHRASE = r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*"
_ENDS_IN_SIBILANT = re.compile(r"(?:s|x|z|ch|sh)$")
_ENDS_IN_CONSONANT_Y = re.compile(r"[^aeiou]y$")


def kind_plural(kind_name: str) -> str:
    """A kind name with its last word in the plural, by the regular English rules: `registry` → `registries`,
    `backlog_item` → `backlog_items`, `brief` → `briefs`."""
    if _ENDS_IN_CONSONANT_Y.search(kind_name):
        return kind_name[:-1] + "ies"
    if _ENDS_IN_SIBILANT.search(kind_name):
        return kind_name + "es"
    return kind_name + "s"


def cites_field(kind_name: str) -> str:
    """The field a record cites records of this kind in, without changing them."""
    return CITES_PREFIX + kind_plural(kind_name)


def relationship_field_name_problem(field_name: str, field_type: str, reference_kinds: tuple[str, ...]) -> str | None:
    """Why a declared reference field's name does not follow the naming form; None when it does, or it is no reference
    field, or its name is one the form keeps."""
    if field_type not in REFERENCE_TYPES or field_name in KEPT_RELATIONSHIP_FIELD_NAMES:
        return None
    if len(reference_kinds) != 1:
        return (
            "a relationship field names the one kind it points to in `reference_kinds`, and is named for it "
            "(pattern:relationship-field-names)"
        )
    target = reference_kinds[0]
    ending = kind_plural(target) if field_type == "references" else target
    if not re.fullmatch(rf"{_VERB_PHRASE}_{re.escape(ending)}", field_name):
        return (
            f"a {field_type} field pointing to {target} is named as a verb phrase and `{ending}`, such as `cites_{ending}` "
            "(pattern:relationship-field-names)"
        )
    return None
