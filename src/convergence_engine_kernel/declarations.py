"""Checking a document-kinds declaration (`document-kinds.yaml`) against the header rules, before anything reads it.

Pure: takes the parsed YAML and returns the problems found, each tagged with the check that reports it. Nothing here
reads a file or raises for a malformed declaration.
"""

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

from convergence_engine_kernel.identity import IdentityClass
from convergence_engine_kernel.migrations.steps import MIGRATE_COMMAND
from convergence_engine_kernel.relationship_fields import (
    REFERENCE_TYPES,
    declared_plurals,
    kernel_plurals,
    relationship_field_name_problem,
)

NAME_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
CITED_AS_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
CAPABILITY_PATTERN = CITED_AS_PATTERN

FIELD_TYPES = frozenset(
    {
        "uuid",
        "slug",
        "text",
        "date",
        "time",
        "scope",
        "slugs",
        "vocabulary",
        "vocabulary_list",
        "reference",
        "references",
        "path",
        "paths",
        "mark",
        "flag",
        "structure",
        "commit",
        "sha256",
        "fingerprint",
        "lint_check",
    }
)
VOCABULARY_TYPES = frozenset({"vocabulary", "vocabulary_list"})
SHAPES = frozenset({"sealed", "living", "event"})
STORAGES = frozenset({"markdown", "yaml"})
REPOSITORIES = frozenset({"engine", "workspace", "group"})
WORKSPACE_REPOSITORIES = frozenset({"workspace", "group"})  # kinds whose documents only a workspace holds
SLUG_FORMS = frozenset({"words", "dated-words"})
IDENTITY_CLASSES = frozenset(str(identity_class) for identity_class in IdentityClass)
# A document supersedes only a document of its own kind: whatever takes its place is the same kind of thing
# (decision:2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind).
SUPERSEDES_FIELD = "supersedes"
OWN_KIND = "its own kind"
# A field named for one kind holds that kind's bare value, so only these types may carry these suffixes.
SINGLE_KIND_SUFFIX_TYPES = {"_uuid": {"uuid"}, "_slug": {"slug"}, "_slugs": {"slugs"}}

_KIND_KEYS = frozenset(
    {
        "name",
        "cited_as",
        "identity_class",
        "shape",
        "storage",
        "repository",
        "homes",
        "slug_form",
        "slug_date_field",
        "fields",
        "required_one_of",
        "required_any_of",
        "reference_keys",
        "sections",
        "optional_sections",
        "section_markers",
        "signed_by",
        "governed_by",
        "folder_document",
        "read_whole",
        "indexed",
        "template",
        "document_schema_version",
        "purpose",
        "plural",
        "is_record",
        "record_reason",
    }
)
# The shapes whose documents are records: each an account of one thing done or decided, written at the time.
RECORD_SHAPES = frozenset({"sealed", "event"})
_REQUIRED_KIND_KEYS = (
    "name",
    "cited_as",
    "document_schema_version",
    "identity_class",
    "shape",
    "storage",
    "repository",
    "homes",
    "fields",
    "sections",
    "signed_by",
    "is_record",
    "record_reason",
)
# The header field every document states, beside its kind's own fields: the version of its kind's schema it was written to
# (decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations).
DOCUMENT_SCHEMA_VERSION_FIELD = "document_schema_version"
_FIELD_KEYS = frozenset({"type", "required", "vocabulary", "reference_kinds", "defined_in", "checked_by", "attested_by_named_member"})
# A field naming a member as the one who did or supplied something counts only when that member's signed statement covers
# it (decision:2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement): a uuid field ending
# ATTESTED_UUID_SUFFIX, or a structure field whose mapping names the member under `member_uuid`.
ATTESTED_KEY = "attested_by_named_member"
ATTESTED_UUID_SUFFIX = "_by_member_uuid"
# A structure field names where its shape is defined and the check that enforces it, so a reader never has to guess.
STRUCTURE_TYPE = "structure"
STRUCTURE_KEYS = ("defined_in", "checked_by")
CHECK_ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*$")
# A home may name a directory after one of the document's own fields, `{field_name}` (a pattern sits under its type), as
# well as `{slug}` and the dated placeholders. Such a field is required and holds one slug or vocabulary value.
HOME_FIELD_PLACEHOLDER = re.compile(r"\{([a-z][a-z0-9]*(?:_[a-z0-9]+)*)\}")
HOME_FIELD_TYPES = frozenset({"slug", "vocabulary"})
SLUG_PLACEHOLDER = "slug"
# What a kind declared by a standard module or an engine must carry beyond the header rules (guideline:document-kind-standard).
DECISION_PREFIX = "decision:"
_GUIDANCE_FIELD = re.compile(r"^#\s*([a-z][a-z0-9]*(?:_[a-z0-9]+)*):")
_TOP_LEVEL_KEY = re.compile(r"^([a-z][a-z0-9]*(?:_[a-z0-9]+)*):")


@dataclass(frozen=True)
class DeclarationProblem:
    check_id: str
    message: str


def _problem(message: str) -> DeclarationProblem:
    return DeclarationProblem("EXTENSION_DECLARATION", message)


def _is_text_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item.strip() for item in value)


def _field_problems(kind_name: str, field_name: Any, spec: Any) -> list[DeclarationProblem]:
    where = f"kind {kind_name}, field {field_name}"
    if not isinstance(field_name, str) or not NAME_PATTERN.match(field_name):
        return [_problem(f"{where}: a field name is lowercase words joined by underscores")]
    if not isinstance(spec, dict) or not set(spec) <= _FIELD_KEYS or "type" not in spec:
        return [
            _problem(
                f"{where}: a field holds `type`, and optionally `required`, `vocabulary`, `reference_kinds`, `defined_in`, `checked_by` "
                f"and `{ATTESTED_KEY}`"
            )
        ]
    field_type = spec["type"]
    if field_type not in FIELD_TYPES:
        return [_problem(f"{where}: type `{field_type}` is not one of {', '.join(sorted(FIELD_TYPES))}")]
    problems: list[DeclarationProblem] = []
    if "required" in spec and not isinstance(spec["required"], bool):
        problems.append(_problem(f"{where}: required is true or false"))
    if (field_type in VOCABULARY_TYPES) != isinstance(spec.get("vocabulary"), str):
        problems.append(_problem(f"{where}: a vocabulary field, and only one, names its registry under `vocabulary`"))
    if "reference_kinds" in spec and (
        field_type not in REFERENCE_TYPES
        or not _is_text_list(spec["reference_kinds"])
        or not spec["reference_kinds"]
        or not all(NAME_PATTERN.match(name) for name in spec["reference_kinds"])
    ):
        problems.append(_problem(f"{where}: only a reference field limits what it names, by a list of kind names in `reference_kinds`"))
    if field_name == SUPERSEDES_FIELD and (field_type not in REFERENCE_TYPES or spec.get("reference_kinds") != [kind_name]):
        problems.append(
            _problem(
                f"{where}: a document supersedes only a document of its own kind, so supersedes is a reference field with "
                f"`reference_kinds: [{kind_name}]`; a declaration in an older shape is brought up to date by `{MIGRATE_COMMAND}`"
            )
        )
    problems.extend(_structure_problems(where, field_type, spec))
    problems.extend(_attested_problems(where, field_name, field_type, spec))
    if field_name.endswith("_on") != (field_type == "date"):
        problems.append(DeclarationProblem("DATE_FIELD_SUFFIX", f"{where}: a date field ends in `_on`, and nothing else does"))
    if field_name.endswith("_at") != (field_type == "time"):
        problems.append(DeclarationProblem("DATE_FIELD_SUFFIX", f"{where}: a time field ends in `_at`, and nothing else does"))
    for suffix, allowed in SINGLE_KIND_SUFFIX_TYPES.items():
        if field_name.endswith(suffix) and field_type not in allowed:
            problems.append(_problem(f"{where}: a field ending `{suffix}` holds one kind's bare value ({', '.join(sorted(allowed))})"))
    return problems


def _attested_problems(where: str, field_name: str, field_type: str, spec: dict[Any, Any]) -> list[DeclarationProblem]:
    """`attested_by_named_member: true` marks a field that names a member as actor: a uuid field ending `_by_member_uuid`,
    or a structure field naming the member under `member_uuid`."""
    if ATTESTED_KEY not in spec:
        return []
    if spec[ATTESTED_KEY] is not True:
        return [_problem(f"{where}: {ATTESTED_KEY} is true, or left out")]
    if field_type == STRUCTURE_TYPE or (field_type == "uuid" and field_name.endswith(ATTESTED_UUID_SUFFIX)):
        return []
    return [
        _problem(
            f"{where}: only a uuid field ending `{ATTESTED_UUID_SUFFIX}`, or a structure field naming the member under "
            f"`member_uuid`, is {ATTESTED_KEY}"
        )
    ]


def _structure_problems(where: str, field_type: str, spec: dict[Any, Any]) -> list[DeclarationProblem]:
    """A structure field, and only one, names where its shape is defined (`defined_in`: a path, optionally followed by
    ` § ` and a heading) and the check that enforces it (`checked_by`: a check ID)."""
    if field_type != STRUCTURE_TYPE:
        if any(key in spec for key in STRUCTURE_KEYS):
            return [_problem(f"{where}: only a structure field names defined_in and checked_by")]
        return []
    problems = []
    defined_in = spec.get("defined_in")
    if not isinstance(defined_in, str) or not defined_in.strip():
        problems.append(_problem(f"{where}: a structure field names where its shape is defined, in defined_in"))
    checked_by = spec.get("checked_by")
    if not isinstance(checked_by, str) or not CHECK_ID_PATTERN.match(checked_by):
        problems.append(_problem(f"{where}: a structure field names the check that enforces its shape, a check ID, in checked_by"))
    return problems


def structure_fields(kinds: Iterable[dict[str, Any]]) -> list[tuple[str, str, str, str]]:
    """Every structure field of well-formed kinds, as (kind, field, defined_in, checked_by)."""
    return [
        (kind["name"], field_name, spec["defined_in"], spec["checked_by"])
        for kind in kinds
        for field_name, spec in kind["fields"].items()
        if spec.get("type") == STRUCTURE_TYPE
    ]


def _header_problems(name: str, identity_class: Any, shape: Any, fields: dict[Any, Any]) -> list[DeclarationProblem]:
    """The first fields are `{kind}_uuid`, then `{kind}_slug`, then `title`; a singleton has none, and an event, never
    cited by name, only its `{kind}_uuid`."""
    if identity_class == "singleton":
        return []
    expected = [f"{name}_uuid", f"{name}_slug", "title"]
    if shape == "event":
        expected = [f"{name}_uuid"]
    elif identity_class == "slug-only":
        expected = [f"{name}_slug", "title"]
    leading = list(fields)[: len(expected)]
    problems = []
    if leading != expected:
        problems.append(_problem(f"kind {name}: the header starts {', '.join(expected)}, in that order"))
    for field_name, field_type in ((f"{name}_uuid", "uuid"), (f"{name}_slug", "slug"), ("title", "text")):
        spec = fields.get(field_name)
        if field_name in expected and isinstance(spec, dict) and (spec.get("type") != field_type or spec.get("required") is not True):
            problems.append(_problem(f"kind {name}: {field_name} is a required {field_type} field"))
    return problems


def _is_folder_home(home: Any) -> bool:
    """A home whose file sits directly inside a folder named by the slug, such as `working-papers/{slug}/x.md`."""
    return isinstance(home, str) and "/{slug}/" in f"/{home}" and "/" not in home.rpartition("/{slug}/")[2]


def _record_side_problems(kind: dict[str, Any], label: str) -> list[DeclarationProblem]:
    """A kind states its side of `registry:terms` `record` and why; a sealed or event kind is always a record."""
    is_record, reason = kind.get("is_record"), kind.get("record_reason")
    if not isinstance(is_record, bool) or not isinstance(reason, str) or not reason.strip() or "\n" in reason.strip():
        return [_problem(f"kind {label}: is_record is true or false, and record_reason one sentence saying why")]
    if kind.get("shape") in RECORD_SHAPES and not is_record:
        return [_problem(f"kind {label}: a sealed or event kind is a record, so is_record is true")]
    return []


def _kind_problems(kind: Any) -> list[DeclarationProblem]:
    if not isinstance(kind, dict):
        return [_problem("each kind is a mapping")]
    name = kind.get("name")
    label = name if isinstance(name, str) else "?"
    missing = [key for key in _REQUIRED_KIND_KEYS if key not in kind]
    unknown = sorted(set(kind) - _KIND_KEYS)
    if missing or unknown:
        hint = f"; a declaration in an older shape is brought up to date by `{MIGRATE_COMMAND}`" if missing else ""
        return [_problem(f"kind {label}: missing keys {missing or 'none'}; unknown keys {unknown or 'none'}{hint}")]
    problems: list[DeclarationProblem] = []
    if not is_schema_version(kind["document_schema_version"]):
        problems.append(_problem(f"kind {label}: document_schema_version is a whole number, 1 or more"))
    if not isinstance(name, str) or not NAME_PATTERN.match(name):
        problems.append(_problem(f"kind {label}: the name is lowercase words joined by underscores"))
    if not isinstance(kind["cited_as"], str) or not CITED_AS_PATTERN.match(kind["cited_as"]):
        problems.append(_problem(f"kind {label}: cited_as is lowercase words joined by hyphens"))
    if "plural" in kind and not (isinstance(kind["plural"], str) and NAME_PATTERN.match(kind["plural"])):
        problems.append(_problem(f"kind {label}: plural is the kind name in the plural, lowercase words joined by underscores"))
    for key, allowed in (("identity_class", IDENTITY_CLASSES | {"slug-only", "singleton"}), ("shape", SHAPES)):
        if kind[key] not in allowed:
            problems.append(_problem(f"kind {label}: {key} is one of {', '.join(sorted(allowed))}"))
    for key, allowed in (("storage", STORAGES), ("repository", REPOSITORIES)):
        if kind[key] not in allowed:
            problems.append(_problem(f"kind {label}: {key} is one of {', '.join(sorted(allowed))}"))
    if kind["shape"] == "sealed" and kind["identity_class"] not in IDENTITY_CLASSES:
        problems.append(_problem(f"kind {label}: a sealed record has a UUID, so it is standing or time-ordered"))
    if kind["shape"] == "event" and kind["identity_class"] != "time-ordered":
        problems.append(_problem(f"kind {label}: an event is named by when it happened, so it is time-ordered"))
    homes = kind["homes"]
    needs_slug = kind["identity_class"] != "singleton" and kind["shape"] != "event"
    if not _is_text_list(homes) or not homes or (needs_slug and not all("{slug}" in home for home in homes)):
        problems.append(
            _problem(f"kind {label}: homes is a non-empty list of paths, each holding {{slug}} unless the kind is a singleton or an event")
        )
    if kind.get("slug_form", "words") not in SLUG_FORMS:
        problems.append(_problem(f"kind {label}: slug_form is one of {', '.join(sorted(SLUG_FORMS))}"))
    fields = kind["fields"]
    if not isinstance(fields, dict) or not fields:
        return [*problems, _problem(f"kind {label}: fields maps each field name to its type")]
    for field_name, spec in fields.items():
        problems.extend(_field_problems(label, field_name, spec))
    if isinstance(name, str):
        problems.extend(_header_problems(name, kind["identity_class"], kind["shape"], fields))
    if kind.get("slug_form") == "dated-words":
        date_field = kind.get("slug_date_field")
        if (
            not isinstance(date_field, str)
            or not isinstance(fields.get(date_field), dict)
            or fields[date_field].get("type") not in ("date", "time")
        ):
            problems.append(
                _problem(
                    f"kind {label}: a dated slug names its date field, a declared date or time field (its date part), in slug_date_field"
                )
            )
    in_month_folders = _is_text_list(homes) and any("{YYYY}/{MM}/" in home and "{DD}" not in home for home in homes)
    if in_month_folders and not isinstance(kind.get("slug_date_field"), str):
        problems.append(
            _problem(f"kind {label}: a home in month folders, {{YYYY}}/{{MM}}, takes them from the date named in slug_date_field")
        )
    for key in ("required_one_of", "required_any_of"):
        groups = kind.get(key, [])
        if not isinstance(groups, list) or not all(_is_text_list(group) and group and set(group) <= set(fields) for group in groups):
            problems.append(_problem(f"kind {label}: {key} lists groups of declared field names"))
    for key in ("sections", "optional_sections", "reference_keys", "governed_by"):
        if key in kind and not _is_text_list(kind[key]):
            problems.append(_problem(f"kind {label}: {key} is a list of names"))
    folder_document = kind.get("folder_document", False)
    if not isinstance(folder_document, bool) or (
        folder_document and not all(_is_folder_home(home) for home in (homes if _is_text_list(homes) else []))
    ):
        problems.append(_problem(f"kind {label}: folder_document is true only when every home is a file inside a folder named {{slug}}"))
    purpose = kind.get("purpose")
    if "purpose" in kind and (not isinstance(purpose, str) or not purpose.strip() or "\n" in purpose.strip()):
        problems.append(_problem(f"kind {label}: purpose is one sentence saying what the kind's documents hold"))
    problems.extend(_record_side_problems(kind, label))
    if "read_whole" in kind and kind["read_whole"] is not True:
        problems.append(_problem(f"kind {label}: read_whole is `true` when present, left out otherwise"))
    problems.extend(_indexed_problems(label, kind, homes))
    markers = kind.get("section_markers", {})
    if not isinstance(markers, dict) or not all(isinstance(text, str) and section in kind["sections"] for section, text in markers.items()):
        problems.append(_problem(f"kind {label}: section_markers maps a declared section to the text it must hold"))
    problems.extend(_home_field_problems(label, homes, fields))
    problems.extend(_template_key_problems(label, kind))
    signed_by = kind["signed_by"]
    if signed_by is not None and (not isinstance(signed_by, str) or not CAPABILITY_PATTERN.match(signed_by)):
        problems.append(_problem(f"kind {label}: signed_by names one capability, or is null"))
    if signed_by is not None and kind["shape"] != "sealed":
        problems.append(_problem(f"kind {label}: only a sealed kind is signed into force"))
    return problems


def home_field_names(home: str) -> list[str]:
    """The document fields a home names a directory after: every `{field_name}` but `{slug}`."""
    return [name for name in HOME_FIELD_PLACEHOLDER.findall(home) if name != SLUG_PLACEHOLDER]


def _indexed_problems(label: str, kind: dict[str, Any], homes: Any) -> list[DeclarationProblem]:
    """`indexed` is `true` when present, on a Markdown kind whose documents are created in a named directory, where its index
    registry sits."""
    if "indexed" not in kind:
        return []
    created_at = homes[-1] if _is_text_list(homes) and homes else ""
    first_directory = PurePosixPath(created_at).parts[0] if "/" in created_at else ""
    if kind["indexed"] is not True or kind.get("storage") != "markdown" or not first_directory or "{" in first_directory:
        message = "indexed is `true` when present, on a Markdown kind whose last home starts with a named directory"
        return [_problem(f"kind {label}: {message}")]
    return []


def _home_field_problems(label: str, homes: Any, fields: dict[Any, Any]) -> list[DeclarationProblem]:
    if not _is_text_list(homes):
        return []
    problems = []
    for home in homes:
        for name in home_field_names(home):
            spec = fields.get(name)
            if not isinstance(spec, dict) or spec.get("type") not in HOME_FIELD_TYPES or spec.get("required") is not True:
                problems.append(
                    _problem(f"kind {label}: the home `{home}` names a directory after `{name}`, a required slug or vocabulary field")
                )
    return problems


def _template_key_problems(label: str, kind: dict[str, Any]) -> list[DeclarationProblem]:
    """A Markdown kind names its template, a path ending `.md` relative to the declaring repository or standard module."""
    template = kind.get("template")
    if template is None:
        if kind["storage"] == "markdown":
            return [_problem(f"kind {label}: a Markdown kind names its template, a path relative to the declaration's root, in `template`")]
        return []
    if not isinstance(template, str) or not template.strip() or template.startswith("/") or ".." in template.split("/"):
        return [_problem(f"kind {label}: template is a path inside the declaring repository or standard module")]
    if kind["storage"] == "markdown" and not template.endswith(".md"):
        return [_problem(f"kind {label}: a Markdown kind's template is a Markdown file")]
    return []


def _specialized_problems(kind: dict[str, Any]) -> list[DeclarationProblem]:
    """What a kind declared by a standard module or an engine carries beyond the header rules, so every kernel tool can read it
    and its adoption can be reviewed: named sections, and the Decision and the standard that govern it."""
    label = kind["name"]
    problems = []
    if kind["storage"] == "yaml":
        # Lint reads only Markdown documents, so a YAML kind declared here would pass every tool unchecked; it is refused
        # until the kernel reads YAML documents of declared kinds.
        problems.append(
            _problem(
                f"kind {label}: a kind a standard module or an engine declares is stored as Markdown; no tool reads its YAML documents"
            )
        )
    if kind["storage"] == "markdown" and not kind["sections"]:
        problems.append(_problem(f"kind {label}: a specialized Markdown kind names its sections, so its prose has fixed places"))
    governed_by = kind.get("governed_by", [])
    decisions = [entry for entry in governed_by if entry.startswith(DECISION_PREFIX)]
    standards = [entry for entry in governed_by if not entry.startswith(DECISION_PREFIX)]
    if not decisions or not standards:
        problems.append(
            _problem(
                f"kind {label}: a specialized kind lists under governed_by the Decision that admitted it and the standard that "
                "says how its documents are written"
            )
        )
    return problems


def _without_line_placeholders(line: str) -> str:
    """A template line without the placeholders that stand for whole optional lines before it: `${role_line}basis:`
    keys `basis`, and `$relations---` closes the front matter. A placeholder value after a key is left alone."""
    stripped = line
    while match := re.match(r"\$\{[a-z_]+\}|\$[a-z_]+(?=---|\$|\{)", stripped):
        stripped = stripped[match.end() :]
    return stripped


def is_schema_version(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


_TEMPLATE_SCHEMA_VERSION = re.compile(rf"^{DOCUMENT_SCHEMA_VERSION_FIELD}: *(\S*) *$", re.MULTILINE)


def template_problems(kind: dict[str, Any], template_text: str) -> list[str]:
    """How a Markdown kind's template departs from its declaration: its front matter keys every required field, states
    every reference field the kind declares (an optional one as a `# field:` guidance line), so a writer sees each
    relationship the kind's documents can state, and names only declared fields; its `##` headings are the kind's sections
    in order, with only its optional sections besides. A kind with no sections leaves its headings free."""
    named = template_text.replace("$uuid_field", f"{kind['name']}_uuid").replace("$slug_field", f"{kind['name']}_slug")
    lines = [_without_line_placeholders(line) for line in named.splitlines()]
    if not lines or lines[0].strip() != "---" or "---" not in (line.strip() for line in lines[1:]):
        return ["the template opens with front matter between `---` lines"]
    end = next(index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    keyed = [match.group(1) for line in lines[1:end] if (match := _TOP_LEVEL_KEY.match(line))]
    guided = [match.group(1) for line in lines[1:end] if (match := _GUIDANCE_FIELD.match(line))]
    fields = kind["fields"]
    problems = []
    missing = [name for name, spec in fields.items() if spec.get("required") and name not in keyed]
    if missing:
        problems.append(f"the template's front matter lacks the required fields {', '.join(missing)}")
    unstated = [name for name, spec in fields.items() if spec.get("type") in ("reference", "references") and name not in [*keyed, *guided]]
    if unstated:
        problems.append(f"the template's front matter does not state the reference fields {', '.join(unstated)}")
    stated = _TEMPLATE_SCHEMA_VERSION.search("\n".join(lines[1:end]))
    if stated is None or stated.group(1) != str(kind["document_schema_version"]):
        version = kind["document_schema_version"]
        problems.append(f"the template's front matter states `{DOCUMENT_SCHEMA_VERSION_FIELD}: {version}`, the kind's own")
    unknown = [name for name in [*keyed, *guided] if name not in fields and name != DOCUMENT_SCHEMA_VERSION_FIELD]
    if unknown:
        problems.append(f"the template names fields the kind does not declare: {', '.join(unknown)}")
    sections = list(kind["sections"])
    if sections:
        optional = set(kind.get("optional_sections", []))
        headings = [line[3:].strip() for line in lines[end + 1 :] if line.startswith("## ")]
        if [heading for heading in headings if heading not in optional] != sections:
            problems.append(f"the template's `##` headings are {headings or 'none'}, not the kind's sections {sections}")
    return problems


def declared_template_problems(raw: Any, read_template: Callable[[str], str | None]) -> list[str]:
    """Each Markdown kind's template, read by its declared path (None when absent), against its declaration. Only for
    a declaration `check_declaration` has passed."""
    problems = []
    for kind in raw["kinds"]:
        template = kind.get("template")
        if template is None:
            continue
        text = read_template(template)
        if text is None:
            problems.append(f"kind {kind['name']}: its template `{template}` does not exist")
        elif kind["storage"] == "markdown":
            problems.extend(f"kind {kind['name']}, template `{template}`: {problem}" for problem in template_problems(kind, text))
    return problems


def relationship_field_name_problems(raw: Any) -> list[str]:
    """Each declared reference field whose name does not follow the naming form of a relationship field
    (pattern:relationship-field-names; RELATIONSHIP_FIELD_NAME). Only for a declaration `check_declaration` has passed."""
    problems = []
    plurals = {**kernel_plurals(), **declared_plurals(raw["kinds"])}
    for kind in raw["kinds"]:
        for field_name, spec in kind["fields"].items():
            problem = relationship_field_name_problem(field_name, spec["type"], tuple(spec.get("reference_kinds", ())), plurals)
            if problem is not None:
                problems.append(f"kind {kind['name']}, field {field_name}: {problem}")
    return problems


def _collision_problems(kinds: Iterable[dict[str, Any]]) -> list[DeclarationProblem]:
    """A field keeps one type, one vocabulary and one set of kinds it may name, everywhere it appears. `supersedes` names
    the declaring kind on each kind, which is one meaning, "its own kind", everywhere."""
    first_seen: dict[str, tuple[str, tuple[Any, Any]]] = {}
    problems: list[DeclarationProblem] = []
    for kind in kinds:
        for field_name, spec in kind["fields"].items():
            limited = tuple(sorted(spec.get("reference_kinds", [])))
            if field_name == SUPERSEDES_FIELD and limited == (kind["name"],):
                limited = (OWN_KIND,)
            signature = (spec.get("type"), spec.get("vocabulary") or (", ".join(limited) if limited else None))
            if field_name not in first_seen:
                first_seen[field_name] = (kind["name"], signature)
            elif first_seen[field_name][1] != signature:
                owner, (first_type, first_vocabulary) = first_seen[field_name]
                problems.append(
                    DeclarationProblem(
                        "FIELD_COLLISION",
                        f"field {field_name} is {signature[0]} ({signature[1] or 'no vocabulary'}) on {kind['name']} "
                        f"but {first_type} ({first_vocabulary or 'no vocabulary'}) on {owner}",
                    )
                )
    return problems


def check_declaration(raw: Any, existing_kinds: Iterable[dict[str, Any]] = (), specialized: bool = False) -> list[DeclarationProblem]:
    """Every problem with a declaration. `existing_kinds` are kinds already declared (the kernel's), raw, for collisions;
    `specialized` holds a standard module's or an engine's declaration to the standard for a specialized kind."""
    if not isinstance(raw, dict) or set(raw) != {"kinds"}:
        found = ", ".join(sorted(map(str, raw))) if isinstance(raw, dict) else "no mapping"
        return [
            _problem(
                f"a declaration holds exactly kinds, not {found}; a file in an older shape is brought up to date by `{MIGRATE_COMMAND}`"
            )
        ]
    kinds = raw["kinds"]
    if not isinstance(kinds, list) or not kinds:
        return [_problem("kinds is a non-empty list")]
    problems = [problem for kind in kinds for problem in _kind_problems(kind)]
    if problems:
        return problems
    if specialized:
        problems = [problem for kind in kinds for problem in _specialized_problems(kind)]
    existing = list(existing_kinds)
    names = [kind["name"] for kind in [*existing, *kinds]]
    cited = [kind["cited_as"] for kind in [*existing, *kinds]]
    for label, values in (("name", names), ("cited_as", cited)):
        repeated = sorted({value for value in values if values.count(value) > 1})
        if repeated:
            problems.append(_problem(f"a kind {label} is declared more than once: {', '.join(repeated)}"))
    return problems + _collision_problems([*existing, *kinds])
