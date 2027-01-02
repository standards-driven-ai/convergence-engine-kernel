"""What the index knows about each document kind, read from the document-kinds declarations by declared type.

Pure: takes parsed declarations and returns the catalog. No field name is hard-coded here; a link field is any field
the declaration types `reference`, `references` or `paths`, and a status field is the vocabulary field the kind names
`standing` or `{something}_status` (decision:2026-11-26-status-fields-are-named-per-vocabulary).
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

LINK_FIELD_TYPES = frozenset({"reference", "references"})
PATH_FIELD_TYPES = frozenset({"path", "paths"})
SLUG_FIELD_TYPES = frozenset({"slug", "slugs"})
STANDING_FIELD = "standing"
STATUS_FIELD_SUFFIX = "_status"


@dataclass(frozen=True)
class KindEntry:
    name: str
    cited_as: str
    sealed: bool
    homes: tuple[str, ...]
    reference_fields: frozenset[str]
    path_fields: frozenset[str]
    slug_fields: frozenset[str]  # declared slug or slugs fields other than its own slug, which may name another kind's documents
    status_field: str | None
    governed_by: tuple[str, ...]  # what governs every document of this kind: document IDs or repository paths
    folder_document: bool = False  # a document of this kind describes the folder it sits in (a consideration)
    read_whole: bool = False  # `read` gives a document of this kind whole, however long, never its outline first
    template: str | None = None  # the declared template's path, relative to the declaring repository or standard module
    living: bool = False  # shape `living`: edited in place, so a citation of it names a version (guideline:versioning § Citations)
    signed: bool = True  # a capability signs it into force (`signed_by`); a sealed kind no capability signs is in force once merged

    @property
    def uuid_field(self) -> str:
        return f"{self.name}_uuid"

    @property
    def slug_field(self) -> str:
        return f"{self.name}_slug"


@dataclass(frozen=True)
class KindCatalog:
    kinds: tuple[KindEntry, ...]

    @property
    def cited_as(self) -> frozenset[str]:
        return frozenset(kind.cited_as for kind in self.kinds)

    @property
    def folder_document_kinds(self) -> frozenset[str]:
        """How the kinds whose documents describe their folder are cited: the kind is found by its declaration, never its name."""
        return frozenset(kind.cited_as for kind in self.kinds if kind.folder_document)

    @property
    def followable_fields(self) -> frozenset[str]:
        """Every field the index reads as a link under its own name: a reference, references or paths field some kind in
        force declares, and a slug field named for a kind (`extends_procedure_slug`)."""
        named = frozenset(name for kind in self.kinds for name in kind.slug_fields if self.kind_named_by(name) is not None)
        return frozenset(name for kind in self.kinds for name in kind.reference_fields | kind.path_fields) | named

    def kind_named_by(self, field_name: str) -> KindEntry | None:
        """`procedure_slug` or `extends_procedure_slug` names a procedure: the longest kind name the field ends with."""
        stem = field_name.removesuffix("_slugs").removesuffix("_slug")
        if stem == field_name:
            return None
        named = [kind for kind in self.kinds if stem == kind.name or stem.endswith("_" + kind.name)]
        return max(named, key=lambda kind: len(kind.name)) if named else None

    def by_name(self, name: str) -> KindEntry | None:
        return next((kind for kind in self.kinds if kind.name == name), None)

    def by_cited_as(self, cited_as: str) -> KindEntry | None:
        return next((kind for kind in self.kinds if kind.cited_as == cited_as), None)

    def kind_of(self, fields: Mapping[str, Any]) -> KindEntry | None:
        """The kind whose `{name}_uuid` the fields hold; the most specific name wins (`procedure_run` over `procedure`)."""
        held = [kind for kind in self.kinds if isinstance(fields.get(kind.uuid_field), str)]
        return max(held, key=lambda kind: len(kind.name)) if held else None


def _status_field(fields: Mapping[str, Any]) -> str | None:
    vocabulary_fields = [name for name, spec in fields.items() if isinstance(spec, dict) and spec.get("type") == "vocabulary"]
    if STANDING_FIELD in vocabulary_fields:
        return STANDING_FIELD
    return next((name for name in vocabulary_fields if name.endswith(STATUS_FIELD_SUFFIX)), None)


def _entry(raw: Mapping[str, Any]) -> KindEntry:
    fields = raw.get("fields") or {}
    typed = {name: spec.get("type") for name, spec in fields.items() if isinstance(spec, dict)}
    governed_by = raw.get("governed_by") or []
    return KindEntry(
        name=str(raw["name"]),
        cited_as=str(raw["cited_as"]),
        sealed=raw.get("shape") == "sealed",
        homes=tuple(str(home) for home in raw.get("homes") or []),
        reference_fields=frozenset(name for name, field_type in typed.items() if field_type in LINK_FIELD_TYPES),
        path_fields=frozenset(name for name, field_type in typed.items() if field_type in PATH_FIELD_TYPES),
        slug_fields=frozenset(
            name for name, field_type in typed.items() if field_type in SLUG_FIELD_TYPES and name != f"{raw['name']}_slug"
        ),
        status_field=_status_field(fields),
        governed_by=tuple(str(item) for item in governed_by if isinstance(item, str)),
        folder_document=raw.get("folder_document") is True,
        read_whole=raw.get("read_whole") is True,
        template=str(raw["template"]) if isinstance(raw.get("template"), str) else None,
        living=raw.get("shape") == "living",
        signed=raw.get("signed_by") is not None,
    )


def catalog_from_declarations(declarations: Iterable[Any]) -> KindCatalog:
    """Every kind the declarations state, in order; a later declaration (an engine's) adds kinds, never replaces one."""
    entries: list[KindEntry] = []
    for declaration in declarations:
        kinds = declaration.get("kinds") if isinstance(declaration, dict) else None
        for raw in kinds or []:
            well_formed = isinstance(raw, dict) and isinstance(raw.get("name"), str) and isinstance(raw.get("cited_as"), str)
            if well_formed and all(entry.name != raw["name"] for entry in entries):
                entries.append(_entry(raw))
    return KindCatalog(tuple(entries))


@dataclass(frozen=True)
class ModuleDeclarer:
    """Where a selected standard module that declares kinds sits in the standard module cache, read from the repository's root."""

    directory: str  # the standard module's files, from which its template and governed_by paths are read
    declaration: str  # its document-kinds declaration
