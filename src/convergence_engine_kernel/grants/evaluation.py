"""Whether a grant holds a capability for a document, and whether one grant's reach contains another's.

Pure. Deny statements are checked first, then allow statements; anything no allow statement covers is refused. Until
the kernel evaluates conditions, an allow statement that carries conditions covers nothing, and a deny statement that
carries them denies as if it had none: an unevaluated condition never widens what a grant holds.
"""

from enum import StrEnum

from convergence_engine_kernel.document_scopes import REPOSITORY_WIDE, STANDARD_MODULE
from convergence_engine_kernel.grants.model import (
    WILDCARD,
    WITHIN_KEYS,
    Coverage,
    Grant,
    Statement,
    Within,
    names_may_denote_one_capability,
)


class Outcome(StrEnum):
    ALLOWED = "allowed"
    DENIED = "denied"
    NOT_ALLOWED = "not-allowed"


def _scope_kind(coverage: Coverage) -> str:
    return REPOSITORY_WIDE if coverage.standard_module_uuid is None else STANDARD_MODULE


def _covers_key(key: str, values: tuple[str, ...], coverage: Coverage) -> bool:
    if key == "engine_uuids":
        return coverage.engine_uuid is not None and (WILDCARD in values or coverage.engine_uuid in values)
    if key == "standard_module_uuids":
        return coverage.standard_module_uuid is not None and coverage.standard_module_uuid in values
    if key == "scope_kinds":
        return _scope_kind(coverage) in values
    if key == "concerns":
        # A statement limited to some concerns never covers a document that lists none.
        return bool(coverage.concerns) and (WILDCARD in values or set(coverage.concerns) <= set(values))
    if key == "written_by_engine_uuids":
        written_by = coverage.written_by_engine_uuid
        return written_by is not None and (WILDCARD in values or written_by in values)
    return coverage.result_kind is not None and (WILDCARD in values or coverage.result_kind in values)


def covers(within: Within, coverage: Coverage) -> bool:
    """A document is covered only when it matches every key the statement narrows by."""
    return all(_covers_key(key, values, coverage) for key in WITHIN_KEYS if (values := within.values(key)) is not None)


def _names(statement: Statement, names: tuple[str, ...], effect: str) -> bool:
    return statement.effect == effect and any(name in statement.capabilities for name in names)


def _denies_a_name_of(statement: Statement, capability: str) -> bool:
    """A deny statement naming the capability under any name it may have, so a deny is never evaded by delegating the other."""
    return statement.effect == "deny" and any(names_may_denote_one_capability(name, capability) for name in statement.capabilities)


def decide(grant: Grant, capability_names: tuple[str, ...], coverage: Coverage) -> Outcome:
    """Whether the grant allows a mark for the document; `capability_names` are every name of the mark's capability a statement may
    list (grants.model.capability_names), so a deny under any of them refuses."""
    if any(_names(statement, capability_names, "deny") and covers(statement.within, coverage) for statement in grant.statements):
        return Outcome.DENIED
    if any(
        _names(statement, capability_names, "allow") and not statement.has_conditions and covers(statement.within, coverage)
        for statement in grant.statements
    ):
        return Outcome.ALLOWED
    return Outcome.NOT_ALLOWED


def _implied_scope_kinds(within: Within) -> tuple[str, ...] | None:
    """A statement limited to standard modules holds only for documents whose scope is a standard module, whether or not it
    says so in `scope_kinds`."""
    if within.values("scope_kinds") is not None:
        return within.values("scope_kinds")
    return (STANDARD_MODULE,) if within.values("standard_module_uuids") is not None else None


def _key_values(within: Within, key: str) -> tuple[str, ...] | None:
    return _implied_scope_kinds(within) if key == "scope_kinds" else within.values(key)


def contains(outer: Within, inner: Within) -> bool:
    """Every document `inner` covers, `outer` covers too."""
    for key in WITHIN_KEYS:
        outer_values, inner_values = _key_values(outer, key), _key_values(inner, key)
        if outer_values is None or WILDCARD in outer_values:
            if outer_values is not None and inner_values is None:
                return False
            continue
        if inner_values is None or WILDCARD in inner_values or not set(inner_values) <= set(outer_values):
            return False
    return True


def overlaps(first: Within, second: Within) -> bool:
    """Some document could be covered by both."""
    for key in WITHIN_KEYS:
        first_values, second_values = _key_values(first, key), _key_values(second, key)
        if first_values is None or second_values is None or WILDCARD in first_values or WILDCARD in second_values:
            continue
        if not set(first_values) & set(second_values):
            return False
    return True


def holds_within(grant: Grant, capability: str, within: Within) -> bool:
    """The grant holds the capability wherever `within` covers: an allow statement without conditions contains it by the name
    as written, and no deny statement for the capability, under any name it may have, overlaps it."""
    if any(_denies_a_name_of(statement, capability) and overlaps(statement.within, within) for statement in grant.statements):
        return False
    return any(
        _names(statement, (capability,), "allow") and not statement.has_conditions and contains(statement.within, within)
        for statement in grant.statements
    )
