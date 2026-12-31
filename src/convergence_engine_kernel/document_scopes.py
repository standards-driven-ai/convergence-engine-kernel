"""A document's scope: the part of the repository the document governs or is about (artifact-types/registry.md § The Document
Header, rule 8). Pure: values in, values or problems out.

`scope` is a mapping. `{scope_kind: repository-wide}` covers the whole repository; `{scope_kind: standard-module,
standard_module_uuid, standard_module_slug}` one standard module, resolved by its UUID, its slug beside it for the reader.
The scope kinds are `registry:scope-kinds`. A document inside a standard module has that module's scope. At the repository's
home, a governing kind's document is repository-wide, and any other document may name a standard module the repository holds
or selects.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from convergence_engine_kernel.identity import uuid_version

SCOPE_FIELD = "scope"
SCOPE_KIND_KEY = "scope_kind"
STANDARD_MODULE_UUID_KEY = "standard_module_uuid"
STANDARD_MODULE_SLUG_KEY = "standard_module_slug"
SCOPE_KINDS_VOCABULARY = "scope-kinds"
REPOSITORY_WIDE = "repository-wide"
STANDARD_MODULE = "standard-module"
STANDARD_MODULE_UUID_VERSION = 4
_SLUG_CHARACTERS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789-")

# The kinds whose documents govern other work: a rule, a standard or what one rests on. The context tool reads a document of one
# of them as governing; scope places one by where it sits. Every other kind's document is about some part of the repository.
GOVERNING_KINDS = frozenset({"decision", "guardrail", "guideline", "pattern", "checklist", "registry", "procedure", "rule", "principle"})


@dataclass(frozen=True)
class StandardModuleIdentity:
    """A standard module as a scope names it: its UUID, which resolves it, and its slug, for the reader."""

    standard_module_uuid: str
    standard_module_slug: str


@dataclass(frozen=True)
class DocumentScope:
    """A document's scope; `standard_module` is None for a repository-wide one."""

    standard_module: StandardModuleIdentity | None = None

    @property
    def scope_kind(self) -> str:
        return REPOSITORY_WIDE if self.standard_module is None else STANDARD_MODULE

    def as_flow_mapping(self) -> str:
        """The scope as written in a document's header."""
        if self.standard_module is None:
            return f"{{{SCOPE_KIND_KEY}: {REPOSITORY_WIDE}}}"
        module = self.standard_module
        return (
            f"{{{SCOPE_KIND_KEY}: {STANDARD_MODULE}, {STANDARD_MODULE_UUID_KEY}: {module.standard_module_uuid}, "
            f"{STANDARD_MODULE_SLUG_KEY}: {module.standard_module_slug}}}"
        )

    def described(self) -> str:
        if self.standard_module is None:
            return REPOSITORY_WIDE
        return f"standard module {self.standard_module.standard_module_slug} ({self.standard_module.standard_module_uuid})"


REPOSITORY_WIDE_SCOPE = DocumentScope()


def module_scope(module: StandardModuleIdentity) -> DocumentScope:
    return DocumentScope(module)


def _is_slug(value: Any) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and set(value) <= _SLUG_CHARACTERS
        and not value.startswith("-")
        and not value.endswith("-")
        and "--" not in value
    )


def scope_shape_problem(value: Any, scope_kinds: Iterable[str]) -> str | None:
    """Why a `scope` value is not a well-formed scope; None when it is."""
    kinds = frozenset(scope_kinds)
    if not isinstance(value, Mapping) or SCOPE_KIND_KEY not in value:
        example = REPOSITORY_WIDE_SCOPE.as_flow_mapping()
        return f"is a mapping naming its `{SCOPE_KIND_KEY}` (registry:{SCOPE_KINDS_VOCABULARY}), such as `{example}`"
    scope_kind = value[SCOPE_KIND_KEY]
    if scope_kind not in kinds:
        return f"`{SCOPE_KIND_KEY}: {scope_kind}` is not in registry:{SCOPE_KINDS_VOCABULARY} ({', '.join(sorted(kinds))})"
    if scope_kind == REPOSITORY_WIDE:
        return None if set(value) == {SCOPE_KIND_KEY} else f"a {REPOSITORY_WIDE} scope holds `{SCOPE_KIND_KEY}` alone"
    if set(value) != {SCOPE_KIND_KEY, STANDARD_MODULE_UUID_KEY, STANDARD_MODULE_SLUG_KEY}:
        return f"a {STANDARD_MODULE} scope holds exactly `{SCOPE_KIND_KEY}`, `{STANDARD_MODULE_UUID_KEY}` and `{STANDARD_MODULE_SLUG_KEY}`"
    if uuid_version(value[STANDARD_MODULE_UUID_KEY]) != STANDARD_MODULE_UUID_VERSION:
        return f"`{STANDARD_MODULE_UUID_KEY}` is the standard module's lowercase version {STANDARD_MODULE_UUID_VERSION} UUID"
    if not _is_slug(value[STANDARD_MODULE_SLUG_KEY]):
        return f"`{STANDARD_MODULE_SLUG_KEY}` is the standard module's slug, lowercase words joined by hyphens"
    return None


def parsed_scope(value: Any) -> DocumentScope | None:
    """The scope a well-formed `scope` value states; None when it is malformed (any registered kind accepted)."""
    if scope_shape_problem(value, (REPOSITORY_WIDE, STANDARD_MODULE)) is not None:
        return None
    if value[SCOPE_KIND_KEY] == REPOSITORY_WIDE:
        return REPOSITORY_WIDE_SCOPE
    return module_scope(StandardModuleIdentity(value[STANDARD_MODULE_UUID_KEY], value[STANDARD_MODULE_SLUG_KEY]))


def placement_problem(scope: DocumentScope, kind_name: str, enclosing_module: StandardModuleIdentity | None) -> str | None:
    """Why a document's scope does not fit where it sits; None when it does. Inside a standard module every document has that
    module's scope; at the repository's home a governing kind's document is repository-wide."""
    if enclosing_module is not None:
        if scope.standard_module == enclosing_module:
            return None
        return f"must be {module_scope(enclosing_module).as_flow_mapping()}, the standard module the document sits in"
    if kind_name in GOVERNING_KINDS and scope.standard_module is not None:
        return (
            f"a {kind_name} governs, so at the repository's own home it is `{REPOSITORY_WIDE_SCOPE.as_flow_mapping()}`; one that "
            "governs a standard module sits inside it"
        )
    return None


def unresolved_module_problem(scope: DocumentScope, known_modules: Mapping[str, str]) -> str | None:
    """Why a standard-module scope at the repository's home names no standard module the repository holds or selects;
    `known_modules` maps each such module's UUID to its slug."""
    module = scope.standard_module
    if module is None:
        return None
    known_slug = known_modules.get(module.standard_module_uuid)
    if known_slug is None:
        return f"names standard module {module.standard_module_uuid}, which this repository neither holds nor selects"
    if known_slug != module.standard_module_slug:
        return f"names standard module {module.standard_module_uuid} as `{module.standard_module_slug}`; its slug is `{known_slug}`"
    return None


def scopes_a_change_may_state(covered: Iterable[DocumentScope]) -> frozenset[DocumentScope]:
    """The scopes a Change may state for the documents it covers: their one scope when they share it; where they span several,
    any of theirs or repository-wide. Empty when it covers no document whose scope is known, which leaves any scope open."""
    scopes = frozenset(covered)
    if len(scopes) <= 1:
        return scopes
    return scopes | {REPOSITORY_WIDE_SCOPE}


def change_scope_problem(stated: DocumentScope, covered: Iterable[DocumentScope]) -> str | None:
    """Why a Change's scope disagrees with the documents it covers; None when it agrees."""
    allowed = scopes_a_change_may_state(covered)
    if not allowed or stated in allowed:
        return None
    listing = "; ".join(sorted(scope.described() for scope in allowed))
    if len(allowed) == 1:
        return f"is {stated.described()}, but every document it covers is {listing}"
    return f"is {stated.described()}, but the documents it covers span several scopes, so it is one of: {listing}"
