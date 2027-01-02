"""The document kinds, read from their declaration, and the engine identity file.

The kernel's kinds are data (`document-kinds.yaml`); for people, `artifact-types/registry.md`. This standard module turns a checked
declaration into typed kinds and places a file in its kind from where it sits.
"""

import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache, cached_property
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

from convergence_engine_kernel.declarations import (
    APPLIES_WHEN_KEY,
    ATTESTED_KEY,
    DOCUMENT_SCHEMA_VERSION_FIELD,
    TEMPLATE_PARTS_KEY,
    check_declaration,
    home_field_names,
    template_part_path,
    template_parts_field,
)
from convergence_engine_kernel.document_scopes import StandardModuleIdentity
from convergence_engine_kernel.empty_fields import holds_nothing
from convergence_engine_kernel.errors import KernelDataMissing, MalformedDocument
from convergence_engine_kernel.identity import UUID_VERSION_OF_CLASS, IdentityClass
from convergence_engine_kernel.kernel_data import kernel_data_root
from convergence_engine_kernel.yaml_loading import YAMLError, load_yaml

DECLARATION_FILE = "document-kinds.yaml"
INDEX_REGISTRY_FILE = "registry.md"

SLUG_WORD = r"[a-z0-9]+(?:-[a-z0-9]+)*"
SLUG_PATTERN = re.compile(rf"^{SLUG_WORD}$")
DATED_SLUG_PATTERN = re.compile(rf"^(?P<date>\d{{4}}-\d{{2}}-\d{{2}})-{SLUG_WORD}$")
SLUG_PATTERN_OF_FORM = {"words": SLUG_PATTERN, "dated-words": DATED_SLUG_PATTERN}


@dataclass(frozen=True)
class FieldDeclaration:
    name: str
    field_type: str
    required: bool
    vocabulary: str | None
    reference_kinds: tuple[str, ...] = ()  # the kinds a reference field may name; empty when it may name any
    attested_by_named_member: bool = False  # the member it names counts only under that member's signed statement
    # Where the field belongs only to some documents: the field the kind's template parts are keyed by, and the values it
    # applies for (`applies_when`); None where it belongs to every document of the kind.
    applies_when: tuple[str, tuple[str, ...]] | None = None

    def applies_to(self, fields: Mapping[str, Any]) -> bool:
        """Whether the field belongs to a document with these header fields."""
        return self.applies_when is None or fields.get(self.applies_when[0]) in self.applies_when[1]


@dataclass(frozen=True)
class DocumentKind:
    name: str
    cited_as: str
    identity_class: IdentityClass
    shape: str
    homes: tuple[str, ...]
    slug_form: str
    slug_date_field: str | None
    fields: tuple[FieldDeclaration, ...]
    required_one_of: tuple[tuple[str, ...], ...]  # groups of which a document holds exactly one field
    reference_keys: tuple[str, ...]
    sections: tuple[str, ...]
    optional_sections: tuple[str, ...]
    section_markers: tuple[tuple[str, str], ...]
    signed_by: str | None
    folder_document: bool = False  # the document describes the folder it sits in, and every file there inherits it
    repository: str = "engine"  # where its documents live: an engine, a workspace or the group
    governed_by: tuple[str, ...] = ()  # what governs every document of the kind: document IDs or paths, each maybe ` § Section`
    template: str | None = None  # relative to the declaring repository or standard module; None for a YAML kind without one
    document_schema_version: int = 1  # the kind's current schema version; each document states the one it was written to
    purpose: str | None = None  # one sentence saying what the kind's documents hold (guideline:document-kind-standard)
    required_any_of: tuple[tuple[str, ...], ...] = ()  # groups of which a document holds at least one field
    indexed: bool = False  # every document is listed in the kind's index registry (`index_registry`)
    is_record: bool | None = None  # its documents are records (registry:terms `record`); None where the kind does not say
    record_reason: str | None = None  # why, in one sentence
    # A path holding one `{field_name}` placeholder: the template part for each value of that field, appended to the
    # template's front matter (`template_parts`); None for a kind with one template for every document.
    template_parts: str | None = None

    def template_part(self, value: str) -> str | None:
        """The path of the template part for one value of the field the kind's parts are keyed by; None without parts."""
        return template_part_path(self.template_parts, value) if self.template_parts else None

    @property
    def uuid_version(self) -> int:
        return UUID_VERSION_OF_CLASS[self.identity_class]

    @property
    def uuid_field(self) -> str:
        return f"{self.name}_uuid"

    @property
    def slug_field(self) -> str:
        return f"{self.name}_slug"

    @property
    def slug_pattern(self) -> re.Pattern[str]:
        return SLUG_PATTERN_OF_FORM[self.slug_form]

    @property
    def index_registry(self) -> str | None:
        """Where an indexed kind's index registry sits, relative to the repository or standard module that holds its documents:
        `registry.md` in the first directory of the home documents are created at. None for a kind that is not indexed."""
        return f"{PurePosixPath(self.homes[-1]).parts[0]}/{INDEX_REGISTRY_FILE}" if self.indexed else None

    @property
    def is_sealed(self) -> bool:
        return self.shape == "sealed"

    @cached_property
    def allowed_fields(self) -> tuple[str, ...]:
        return tuple(field.name for field in self.fields)

    @cached_property
    def allowed_field_set(self) -> frozenset[str]:
        return frozenset(self.allowed_fields)

    @cached_property
    def required_fields(self) -> tuple[str, ...]:
        """The fields every document of the kind holds; a field required only where it applies is not among them."""
        return tuple(field.name for field in self.fields if field.required and field.applies_when is None)

    def fields_applying(self, fields: Mapping[str, Any]) -> tuple[FieldDeclaration, ...]:
        """The declared fields that belong to a document with these header fields."""
        return tuple(field for field in self.fields if field.applies_to(fields))

    @cached_property
    def attested_fields(self) -> tuple[FieldDeclaration, ...]:
        """The fields naming a member as the one who did or supplied something, which count only under that member's
        signed statement."""
        return tuple(field for field in self.fields if field.attested_by_named_member)

    def shape_problems(self, fields: Mapping[str, Any]) -> list[str]:
        """How a document's header fields fall outside the kind's current shape, which its keys alone tell: a required
        field missing or holding nothing, a field the kind does not declare, a group it must hold one of. Empty when the
        header is in that shape."""
        problems = []
        applying = self.fields_applying(fields)
        required = [field.name for field in applying if field.required]
        missing = [name for name in required if name not in fields or holds_nothing(fields[name])]
        unknown = [name for name in fields if name not in self.allowed_field_set and name != DOCUMENT_SCHEMA_VERSION_FIELD]
        inapplicable = [field for field in self.fields if field.name in fields and not field.applies_to(fields)]
        if missing:
            problems.append(f"missing fields, or required fields that hold nothing: {', '.join(missing)}")
        if unknown:
            problems.append(f"fields not allowed on a {self.name}: {', '.join(unknown)} (allowed: {', '.join(self.allowed_fields)})")
        for field in inapplicable:
            assert field.applies_when is not None  # a field without a condition applies everywhere
            keyed_by, values = field.applies_when
            holds = fields.get(keyed_by)
            problems.append(
                f"{field.name} belongs only to a {self.name} whose {keyed_by} is {', '.join(values)}, and this one's is {holds}"
            )
        problems += [
            f"a {self.name} holds exactly one of {', '.join(group)}"
            for group in self.required_one_of
            if len([name for name in group if name in fields]) != 1
        ]
        problems += [
            f"a {self.name} holds at least one of {', '.join(group)}"
            for group in self.required_any_of
            if not any(name in fields for name in group)
        ]
        return problems

    def fields_of_type(self, *field_types: str) -> tuple[FieldDeclaration, ...]:
        return tuple(field for field in self.fields if field.field_type in field_types)


@dataclass(frozen=True)
class LocatedDocument:
    kind: DocumentKind
    expected_slug: str
    # The standard module a document sits inside, whose scope it then has; None for a document at the repository's own home.
    enclosing_module: StandardModuleIdentity | None = None
    folder_day: datetime.date | None = None  # for a home in dated folders, the day its folders name; None if not a real day
    in_dated_folders: bool = False
    # For a home in month folders, the year and month its folders name, which the document's own date must fall in.
    folder_month: tuple[int, int] | None = None
    # For a home with a directory named after a field (`patterns/{pattern_type}/{slug}.md`), each such field and the
    # value its directory names, which the document's own field must equal.
    home_fields: tuple[tuple[str, str], ...] = ()


# A home may sit in dated folders, `{YYYY}/{MM}/{DD}`: the UTC day the document's time-ordered UUID was minted.
DATED_FOLDERS = "{YYYY}/{MM}/{DD}"
_DATED_FOLDER_PATTERN = r"(?P<year>\d{4})/(?P<month>\d{2})/(?P<day>\d{2})"
# Or in month folders, `{YYYY}/{MM}`: the year and month of the document's own date (its kind's `slug_date_field`), so a
# scope's Decisions stay in folders small enough to browse however many its group writes.
MONTH_FOLDERS = "{YYYY}/{MM}"
_MONTH_FOLDER_PATTERN = r"(?P<folder_year>\d{4})/(?P<folder_month>\d{2})"
_HOME_FIELD_GROUP = "home_field_"


def _home_pattern(home: str) -> re.Pattern[str]:
    pattern = (
        re.escape(home)
        .replace(re.escape("{slug}"), "(?P<slug>[^/]+)")
        .replace(re.escape(DATED_FOLDERS), _DATED_FOLDER_PATTERN)
        .replace(re.escape(MONTH_FOLDERS), _MONTH_FOLDER_PATTERN)
    )
    for name in home_field_names(home):
        pattern = pattern.replace(re.escape(f"{{{name}}}"), f"(?P<{_HOME_FIELD_GROUP}{name}>[^/]+)")
    return re.compile("^" + pattern + "$")


def home_path(home: str, slug: str, day: datetime.date | None = None, field_values: dict[str, str] | None = None) -> str:
    """Where a document with this slug lives; a home in dated folders needs the day its UUID was minted, a home in month
    folders the document's own date, and a home with a directory named after a field needs that field's value."""
    path = home
    for name in home_field_names(home):
        if not field_values or name not in field_values:
            raise ValueError(f"{home} names a directory after {name}, so it needs that field's value")
        path = path.replace(f"{{{name}}}", field_values[name])
    path = path.replace("{slug}", slug)
    if DATED_FOLDERS in path:
        if day is None:
            raise ValueError(f"{home} sits in dated folders, so it needs the day its UUID was minted")
        path = path.replace(DATED_FOLDERS, f"{day:%Y}/{day:%m}/{day:%d}")
    elif MONTH_FOLDERS in path:
        if day is None:
            raise ValueError(f"{home} sits in month folders, so it needs the document's date")
        path = path.replace(MONTH_FOLDERS, f"{day:%Y}/{day:%m}")
    return path


def without_month_folders(home: str) -> str | None:
    """A home in month folders as it read before them (`decisions/{slug}.md`), so a document left there can be named; None
    for any other home."""
    return home.replace(f"{MONTH_FOLDERS}/", "") if MONTH_FOLDERS in home and DATED_FOLDERS not in home else None


def _folder_day(match: re.Match[str]) -> datetime.date | None:
    try:
        return datetime.date(int(match.group("year")), int(match.group("month")), int(match.group("day")))
    except ValueError:
        return None


class DocumentLocator(Protocol):
    """What places a repository path in its kind: one set of kinds, or the kinds in force in each of a repository's projects."""

    def locate(self, relative_path: PurePosixPath) -> LocatedDocument | None: ...


class DocumentKinds:
    """A set of declared kinds, in declaration order, which decides where a path matching several homes belongs."""

    def __init__(self, kinds: tuple[DocumentKind, ...]) -> None:
        self.kinds = kinds
        self._homes = tuple((kind, _home_pattern(home)) for kind in kinds for home in kind.homes if home.endswith(".md"))
        self._homes_before_month_folders = tuple(
            (kind, _home_pattern(before))
            for kind in kinds
            for home in kind.homes
            if home.endswith(".md") and (before := without_month_folders(home)) is not None
        )

    def __getitem__(self, name: str) -> DocumentKind:
        for kind in self.kinds:
            if kind.name == name:
                return kind
        raise KeyError(name)

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(kind.name for kind in self.kinds)

    @property
    def index_registries(self) -> dict[str, str]:
        """Each indexed kind's index registry, relative to the repository or standard module that holds its documents, and the
        kind it lists; the kinds' declarations are the one list of them."""
        return {kind.index_registry: kind.name for kind in self.kinds if kind.index_registry is not None}

    def by_cited_as(self, cited_as: str) -> DocumentKind | None:
        return next((kind for kind in self.kinds if kind.cited_as == cited_as), None)

    def locate(self, relative_path: PurePosixPath, enclosing_module: StandardModuleIdentity | None = None) -> LocatedDocument | None:
        """The kind and expected slug of a governed Markdown file, from where it sits; None if it is not a document.

        `relative_path` is relative to the repository's root, or to a standard module's root for a document inside a standard module,
        which is then `enclosing_module`."""
        if relative_path.name == "README.md":
            return None
        text = relative_path.as_posix()
        for kind, pattern in self._homes:
            match = pattern.match(text)
            if match:
                dated = "year" in match.groupdict()
                in_month_folders = "folder_year" in match.groupdict()
                return LocatedDocument(
                    kind=kind,
                    expected_slug=match.group("slug"),
                    enclosing_module=enclosing_module,
                    folder_day=_folder_day(match) if dated else None,
                    in_dated_folders=dated,
                    folder_month=(int(match.group("folder_year")), int(match.group("folder_month"))) if in_month_folders else None,
                    home_fields=tuple(
                        (group.removeprefix(_HOME_FIELD_GROUP), value)
                        for group, value in match.groupdict().items()
                        if group.startswith(_HOME_FIELD_GROUP)
                    ),
                )
        return None

    def left_outside_month_folders(self, relative_path: PurePosixPath) -> DocumentKind | None:
        """The kind whose home is now in month folders, for a file still where that home was before them; else None."""
        if relative_path.name == "README.md":
            return None
        text = relative_path.as_posix()
        return next((kind for kind, pattern in self._homes_before_month_folders if pattern.match(text)), None)


def _field(name: str, spec: dict[str, Any]) -> FieldDeclaration:
    return FieldDeclaration(
        name=name,
        field_type=spec["type"],
        required=spec.get("required", False),
        vocabulary=spec.get("vocabulary"),
        reference_kinds=tuple(spec.get("reference_kinds", ())),
        attested_by_named_member=spec.get(ATTESTED_KEY) is True,
        applies_when=_applies_when(spec.get(APPLIES_WHEN_KEY)),
    )


def _applies_when(condition: Any) -> tuple[str, tuple[str, ...]] | None:
    if not isinstance(condition, dict) or len(condition) != 1:
        return None
    ((keyed_by, values),) = condition.items()
    return (str(keyed_by), tuple(str(value) for value in values))


def parse_kind(raw: dict[str, Any]) -> DocumentKind:
    """A kind from a declaration entry that `check_declaration` has passed."""
    return DocumentKind(
        name=raw["name"],
        cited_as=raw["cited_as"],
        identity_class=IdentityClass(raw["identity_class"]),
        shape=raw["shape"],
        homes=tuple(raw["homes"]),
        slug_form=raw.get("slug_form", "words"),
        slug_date_field=raw.get("slug_date_field"),
        fields=tuple(_field(name, spec) for name, spec in raw["fields"].items()),
        required_one_of=tuple(tuple(group) for group in raw.get("required_one_of", [])),
        reference_keys=tuple(raw.get("reference_keys", [])),
        sections=tuple(raw["sections"]),
        optional_sections=tuple(raw.get("optional_sections", [])),
        section_markers=tuple(raw.get("section_markers", {}).items()),
        signed_by=raw["signed_by"],
        folder_document=raw.get("folder_document", False) is True,
        repository=str(raw.get("repository", "engine")),
        governed_by=tuple(item for item in raw.get("governed_by", []) if isinstance(item, str)),
        template=raw.get("template"),
        document_schema_version=raw["document_schema_version"],
        purpose=raw.get("purpose"),
        required_any_of=tuple(tuple(group) for group in raw.get("required_any_of", [])),
        indexed=raw.get("indexed") is True,
        is_record=raw.get("is_record"),
        record_reason=raw.get("record_reason"),
        template_parts=raw.get(TEMPLATE_PARTS_KEY) if template_parts_field(raw) else None,
    )


def kinds_from_declaration(raw: Any, source: str) -> DocumentKinds:
    """The kinds a declaration states; MalformedRecord, naming every problem, if it breaks a header rule.

    Only standing and time-ordered Markdown kinds are read as documents today; a declaration may state the others.
    """
    problems = check_declaration(raw)
    if problems:
        raise MalformedDocument(f"{source}: " + "; ".join(f"{problem.check_id}: {problem.message}" for problem in problems))
    readable = [kind for kind in raw["kinds"] if kind["storage"] == "markdown" and kind["identity_class"] in {"standing", "time-ordered"}]
    return DocumentKinds(tuple(parse_kind(kind) for kind in readable))


def read_declaration(text: str, source: str) -> Any:
    try:
        return load_yaml(text)
    except YAMLError as error:
        raise MalformedDocument(f"{source} does not parse: {str(error).splitlines()[0]}") from error


@cache
def _kernel_declaration() -> Any:
    path = kernel_data_root() / DECLARATION_FILE
    if not path.is_file():
        raise KernelDataMissing(f"the kernel's document-kinds declaration is missing ({path})")
    return read_declaration(path.read_text(encoding="utf-8"), DECLARATION_FILE)


def kernel_declared_kinds() -> list[dict[str, Any]]:
    """Every kind the kernel declares, raw, a YAML kind included: what an extension's declaration is checked against."""
    kernel_kinds()  # the declaration is checked before any kind is read from it
    return list(_kernel_declaration()["kinds"])


def kinds_with_extensions(declarations: list[tuple[str, Any]]) -> DocumentKinds:
    """The kernel's kinds followed by those each extension declares, in order: `(source, parsed declaration)` pairs.

    Each declaration is checked against the kernel's kinds and every declaration before it, so a kind name, a citation
    prefix or a field type claimed twice fails loudly, naming its source."""
    return accepted_declarations([ExtensionDeclaration(label=source, raw=raw) for source, raw in declarations], [])[0]


@dataclass(frozen=True)
class ExtensionDeclaration:
    """A document-kinds declaration beside the kernel's: a selected standard module's, or a repository's own."""

    label: str  # where it was read, for messages
    raw: Any
    path: Path | None = None  # the repository's own file; None for a standard module's

    @property
    def kinds(self) -> list[dict[str, Any]]:
        return list(self.raw["kinds"])


def repository_declaration(directory: Path, label: str = DECLARATION_FILE) -> ExtensionDeclaration | None:
    """The `document-kinds.yaml` a repository (or one of its projects) holds at `directory`, unless that is the kernel's own
    file. None when there is none or it does not parse; lint reports a file that does not parse (EXTENSION_DECLARATION)."""
    path = directory / DECLARATION_FILE
    if not path.is_file() or path.resolve() == (kernel_data_root() / DECLARATION_FILE).resolve():
        return None
    try:
        raw = read_declaration(path.read_text(encoding="utf-8"), label)
    except MalformedDocument:
        return None
    return ExtensionDeclaration(label=label, raw=raw, path=path.resolve())


def accepted_declarations(
    required: list[ExtensionDeclaration], optional: list[ExtensionDeclaration]
) -> tuple[DocumentKinds, tuple[ExtensionDeclaration, ...]]:
    """The kernel's kinds, then each declaration's in order, and the declarations taken.

    A required declaration (a selected standard module's) with a problem stops the tool, naming its source. An optional one (a
    repository's own) with a problem is left out, so every tool still reads the documents it can; lint reports the
    problems on the file itself (EXTENSION_DECLARATION, FIELD_COLLISION)."""
    kernel = kernel_kinds()
    existing = kernel_declared_kinds()
    kinds = list(kernel.kinds)
    taken: list[ExtensionDeclaration] = []
    for declaration, must_hold in [*((item, True) for item in required), *((item, False) for item in optional)]:
        problems = check_declaration(declaration.raw, existing, specialized=True)
        if problems:
            if must_hold:
                raise MalformedDocument(
                    f"{declaration.label}: " + "; ".join(f"{problem.check_id}: {problem.message}" for problem in problems)
                )
            continue
        existing.extend(declaration.kinds)
        kinds.extend(kinds_from_declaration(declaration.raw, declaration.label).kinds)
        taken.append(declaration)
    return DocumentKinds(tuple(kinds)), tuple(taken)


@cache
def kernel_kinds() -> DocumentKinds:
    """The kernel's own kinds read as documents, from the declaration it carries."""
    return kinds_from_declaration(_kernel_declaration(), DECLARATION_FILE)


@cache
def kernel_declared_kind(name: str) -> DocumentKind:
    """Any kind the kernel declares, a YAML kind included, for the check that owns its file."""
    kernel_kinds()  # the declaration is checked before any kind is read from it
    raw = next((kind for kind in _kernel_declaration()["kinds"] if kind["name"] == name), None)
    if raw is None:
        raise KernelDataMissing(f"the kernel declares no kind `{name}` ({DECLARATION_FILE})")
    return parse_kind(raw)


# The run log: one YAML file per review-battery run, never edited, so parallel sessions never conflict. Time-ordered
# and never cited by name, so it has no slug; its file name is its time and branch (`guideline:review-battery` § Run Log).
RUN_LOG_KIND = "run_log"
_RUN_LOG = kernel_declared_kind(RUN_LOG_KIND)
RUN_LOG_DIRECTORY = str(PurePosixPath(_RUN_LOG.homes[0]).parent)
RUN_LOG_UUID_VERSION = _RUN_LOG.uuid_version
RUN_LOG_REQUIRED_FIELDS = _RUN_LOG.required_fields
RUN_LOG_OPTIONAL_FIELDS = tuple(name for name in _RUN_LOG.allowed_fields if name not in RUN_LOG_REQUIRED_FIELDS)
RUN_LOG_FILE_NAME = re.compile(
    rf"^(?P<date>\d{{4}}-\d{{2}}-\d{{2}})-(?P<time>\d{{4}})-{SLUG_WORD}-(?P<uuid>[0-9a-f]{{8}}(?:-[0-9a-f]{{4}}){{3}}-[0-9a-f]{{12}})\.yaml$"
)
VERDICT_CLASSES = ("violation", "escalation", "pending-approval", "advisory")  # pattern:review-findings § Verdict Classes

ENGINE_IDENTITY_FILE = "engine.yaml"
ENGINE_UUID_VERSION = UUID_VERSION_OF_CLASS[IdentityClass.STANDING]
ENGINE_FIELDS = (
    "engine_uuid",
    "engine_slug",
    "engine_name",
    "engine_purpose",
    "engine_version",
    "produced_result_kinds",
)

# The one mark that signs a document into force (decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant).
# When the member gave the approval, stated to an agent or given by running the tool, in UTC; signing later proves it.
RATIFIED_STATEMENT_FIELD = "stated_at"
RATIFIED_FIELDS = ("member_uuid", "capability", "ratified_on", RATIFIED_STATEMENT_FIELD)
# Only in a workspace: the grant the member signed under. An official repository (the kernel, an engine, the standards)
# names no workspace, so its marks carry no grant (guideline:members-and-grants § Where Members and Grants Are Read).
RATIFIED_GRANT_FIELD = "grant"
# Once where a member signed, now refused: a mark records when the approval was given, never where
# (decision:2027-01-02-each-of-the-document-tools-flags-is-named-for-the-field-it-fills). No record held it, so none migrates.
RETIRED_MARK_SOURCE_FIELD = "source"
# Once on a stated approval, now refused: a mark never keeps the member's words (`engine-migrate` drops it).
RETIRED_MARK_FIELDS = ("quote",)
# Added with a grant, in a workspace: the facts of the document the grant was checked against (guideline:members-and-grants).
RATIFIED_COVERAGE_FIELD = "covered_as"
# Added when review required a correction that changes no ruling: each correcting commit, in order; the mark keeps holding
# (guideline:members-and-grants § Ratifying a Record, 4). An altering change removes the mark instead.
RATIFIED_CORRECTIONS_FIELD = "corrected_in"


def folder_document_kind(kinds: DocumentKinds) -> DocumentKind:
    """The kind whose document describes a working-paper folder (a consideration), found by its declaration, not its name."""
    found = [kind for kind in kinds.kinds if kind.folder_document]
    if len(found) != 1:
        raise KernelDataMissing(f"the document kinds declare {len(found)} folder-document kinds; exactly one is expected")
    return found[0]


# A source is what a tool saved as received, never edited once it reaches the default branch (artifact-types/registry.md § Source).
SOURCE_KIND = "source"
GRANT_KIND = "grant"
MEMBER_KIND = "member"
GRANT_UUID_VERSION = UUID_VERSION_OF_CLASS[IdentityClass.STANDING]

# A field that may cite documents of several kinds holds reference objects with these keys.
REFERENCE_OBJECT_FIELDS = ("document_kind", "document_uuid", "document_title")
# At most one of `section` and `part`; `workspace_uuid` names another workspace that holds the document. A citation names
# the version it read in `version`: `v{n}`, or `v{base}+{tag}` while the Change making it is unmerged
# (guideline:versioning § Citations). On a standard, a Decision's entry may name in `backs_section` the heading of the
# standard's own part it backs; an entry naming none backs the whole standard
# (decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it).
REFERENCE_OBJECT_OPTIONAL_FIELDS = ("section", "part", "workspace_uuid", "version", "backs_section")
BACKS_SECTION_FIELD = "backs_section"
# The retired read point, on a citation or once for a whole result; `engine-migrate` turns it into a version.
READ_AT_COMMIT_FIELD = "read_at_commit"
# A field named for one kind ends in one of these and holds the bare value, never `kind:value`.
SINGLE_KIND_FIELD_SUFFIXES = ("_slug", "_slugs", "_uuid", "_uuids")
# The relationship fields a later sealed record writes about an earlier one.
RELATIONSHIP_FIELDS = ("supersedes", "revises", "extends", "retires", "carries_forward")


def referenceable_uuid_versions(kinds: DocumentKinds) -> dict[str, int]:
    """The UUID version of every kind a reference object may name."""
    return {kind.name: kind.uuid_version for kind in kinds.kinds} | {"engine": ENGINE_UUID_VERSION, RUN_LOG_KIND: RUN_LOG_UUID_VERSION}
