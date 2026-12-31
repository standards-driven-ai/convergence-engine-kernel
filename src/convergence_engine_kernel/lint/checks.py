"""Pure checks over one record, read against its kind's declaration, and over the engine identity file."""

import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from convergence_engine_kernel.declarations import RECORD_SCHEMA_VERSION_FIELD, is_schema_version
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.grants.model import covered_as_problems
from convergence_engine_kernel.identity import minted_on, uuid_version
from convergence_engine_kernel.lint.findings import Finding
from convergence_engine_kernel.markdown import headings, lines_outside_fences
from convergence_engine_kernel.migrations.steps import MIGRATE_COMMAND, OLDER_SHAPE_HINT
from convergence_engine_kernel.modules.engine_slots import (
    STANDARDS_DEFAULT_BUNDLE_FIELD,
    STANDARDS_SLOTS_FIELD,
    default_bundle_problems,
    standards_slot_problems,
)
from convergence_engine_kernel.record_kinds import (
    ENGINE_FIELDS,
    ENGINE_UUID_VERSION,
    GRANT_KIND,
    GRANT_UUID_VERSION,
    RATIFIED_COVERAGE_FIELD,
    RATIFIED_FIELDS,
    RATIFIED_GRANT_FIELD,
    RATIFIED_SOURCE_FIELD,
    RATIFIED_STATEMENT_FIELD,
    READ_AT_COMMIT_FIELD,
    REFERENCE_OBJECT_FIELDS,
    REFERENCE_OBJECT_OPTIONAL_FIELDS,
    RELATIONSHIP_FIELDS,
    REPOSITORY_SCOPE,
    RETIRED_MARK_FIELDS,
    RUN_LOG_BACKFILL_FIELDS,
    RUN_LOG_BACKFILL_SCHEMA_VERSION,
    RUN_LOG_CHANGE_SIZE_FIELDS,
    RUN_LOG_FILE_NAME,
    RUN_LOG_OPTIONAL_FIELDS,
    RUN_LOG_READING_FIELDS,
    RUN_LOG_READING_KINDS,
    RUN_LOG_REQUIRED_FIELDS,
    RUN_LOG_RERUN_PASS,
    RUN_LOG_REVIEWER_FIELDS,
    RUN_LOG_REVIEWER_OPTIONAL_FIELDS,
    RUN_LOG_SCHEMA_VERSION,
    RUN_LOG_TIME_FIELDS,
    RUN_LOG_TOKEN_COUNTS,
    RUN_LOG_TURN_FIELDS,
    RUN_LOG_UUID_VERSION,
    SINGLE_KIND_FIELD_SUFFIXES,
    SLUG_PATTERN,
    VERDICT_CLASSES,
    FieldDeclaration,
    LocatedRecord,
    RecordKind,
)
from convergence_engine_kernel.standings import Relationships
from convergence_engine_kernel.utc_times import UTC_TIME_EXAMPLE, as_aware_time, not_in_utc_message, times_not_in_utc
from convergence_engine_kernel.versions.change_records import CHANGE_UUID_VERSION
from convergence_engine_kernel.versions.citations import is_full_commit, read_point_problem

CAPABILITY_PATTERN = SLUG_PATTERN
CITATION_PATTERN = re.compile(r"^`?(?P<prefix>[a-z][a-z0-9-]*):(?P<slug>[a-z0-9][a-z0-9.-]*)`?$")
_URL = re.compile(r"^https?://\S+$")
# A session's ID or address: never part of a mark, which holds the time, the member and the words.
SESSION_REFERENCE = re.compile(r"(?i)\bsession_[0-9a-z]{6,}|/sessions?/|[?&]session(?:_?id)?=")
_KIND_PREFIX = re.compile(r"^[a-z][a-z0-9-]*:")


@dataclass(frozen=True)
class Vocabularies:
    """The values of each vocabulary registry, by its slug."""

    values: Mapping[str, frozenset[str]]

    def of(self, registry_slug: str) -> frozenset[str]:
        return self.values.get(registry_slug, frozenset())


# Paths fields that may name a file no longer present: a Change names the files it deleted.
PATHS_MAY_BE_GONE = frozenset({"changed_paths"})


@dataclass(frozen=True)
class RecordReference:
    field: str
    record_kind: str
    record_uuid: str
    record_title: str
    section: str | None = None
    part: str | None = None
    workspace_uuid: str | None = None
    read_at_commit: str | None = None
    read_after_change_uuid: str | None = None


@dataclass(frozen=True)
class RecordSummary:
    """What the checks across records need to know about one record."""

    path: str
    kind_name: str
    cited_as: str
    slug: str
    record_uuid: str
    title: str | None = None
    references: tuple[RecordReference, ...] = ()
    relationships: Relationships = field(default_factory=Relationships)
    sealed: bool = False
    ratified: bool = False
    decided_on: datetime.date | None = None
    headings: frozenset[str] = frozenset()
    sources: tuple[str, ...] = ()
    stated_paths: tuple[tuple[str, str], ...] = ()  # (field, path) for every field the kind types `paths`
    mark: Mapping[str, Any] | None = None  # a well-formed `ratified` mark, as written
    scope: str | None = None
    concerns: tuple[str, ...] = ()
    read_at_commit: str | None = None  # the result-wide read point of its citations
    standing: str | None = None  # a living record's stored standing
    selected_module_slug: str | None = None  # the selected standard module it sits in; None for this repository's and the kernel's


@dataclass(frozen=True)
class RecordCheckResult:
    findings: list[Finding]
    summary: RecordSummary | None


@dataclass(frozen=True)
class ForbiddenTerm:
    term: str
    say_instead: str


def as_date(value: Any) -> datetime.date | None:
    if isinstance(value, datetime.date) and not isinstance(value, datetime.datetime):
        return value
    if isinstance(value, str) and len(value) == 10:
        try:
            return datetime.date.fromisoformat(value)
        except ValueError:
            return None
    return None


def _is_time(value: Any) -> bool:
    if isinstance(value, datetime.datetime):
        return True
    if isinstance(value, str):
        try:
            datetime.datetime.fromisoformat(value)
        except ValueError:
            return False
        return "T" in value
    return False


def is_text(value: Any) -> bool:
    return isinstance(value, str) and value.strip() != "" and "\n" not in value.strip()


def _is_repository_path(value: Any) -> bool:
    return is_text(value) and not value.startswith("/") and ".." not in value.split("/") and not _URL.match(value)


def source_problem(value: Any) -> str | None:
    """A mark's `source` names where it was signed: a URL, a repository path, or a cited record; never a session."""
    if not is_text(value):
        return "must name, on one line, where the member signed"
    if SESSION_REFERENCE.search(value):
        return "never names a session's ID or address: a mark holds the time, the member and the words"
    if _URL.match(value) or CITATION_PATTERN.match(value) or ("/" in value and _is_repository_path(value)):
        return None
    return "must be a URL, a repository path, or a cited record (`kind:slug`), so it resolves"


def _vocabulary_list_problem(value: Any, allowed: frozenset[str]) -> str | None:
    if not isinstance(value, list) or not value:
        return "must be a non-empty list"
    if len(set(map(str, value))) != len(value):
        return "lists a value more than once"
    unknown = [str(item) for item in value if item not in allowed]
    return f"holds values not in its registry: {', '.join(unknown)}" if unknown else None


def _reference_object_problem(entry: Any, versions: Mapping[str, int], allowed_extra: tuple[str, ...]) -> str | None:
    allowed_keys = set(REFERENCE_OBJECT_FIELDS + REFERENCE_OBJECT_OPTIONAL_FIELDS + allowed_extra)
    if not isinstance(entry, dict) or not set(REFERENCE_OBJECT_FIELDS) <= set(entry) or not set(entry) <= allowed_keys:
        optional = REFERENCE_OBJECT_OPTIONAL_FIELDS + allowed_extra
        return f"holds exactly {', '.join(REFERENCE_OBJECT_FIELDS)}, and optionally {', '.join(optional)}"
    record_kind, record_uuid = entry["record_kind"], entry["record_uuid"]
    if record_kind not in versions:
        return f"record_kind `{record_kind}` is not a known kind ({', '.join(versions)})"
    if uuid_version(record_uuid) != versions[record_kind]:
        return f"record_uuid must be the {record_kind}'s own lowercase version {versions[record_kind]} UUID"
    if not is_text(entry["record_title"]):
        return "record_title must be the referenced record's title, on one line"
    if "section" in entry and "part" in entry:
        return "names at most one of section and part"
    for key in ("section", "part"):
        if key in entry and not is_text(entry[key]):
            return f"{key} must be one line of text"
    if "workspace_uuid" in entry and uuid_version(entry["workspace_uuid"]) != 4:
        return "workspace_uuid must be the workspace's lowercase version 4 UUID"
    if "read_after_change_uuid" in entry and uuid_version(entry["read_after_change_uuid"]) != CHANGE_UUID_VERSION:
        return "read_after_change_uuid must be the Change's lowercase version 7 UUID"
    return read_point_problem(entry)


def _as_reference(field_name: str, entry: dict[str, Any]) -> RecordReference:
    return RecordReference(
        field=field_name,
        record_kind=entry["record_kind"],
        record_uuid=entry["record_uuid"],
        record_title=entry["record_title"],
        section=entry.get("section"),
        part=entry.get("part"),
        workspace_uuid=entry.get("workspace_uuid"),
        read_at_commit=entry.get("read_at_commit"),
        read_after_change_uuid=entry.get("read_after_change_uuid"),
    )


@dataclass
class _RecordContext:
    path: str
    kind: RecordKind
    vocabularies: Vocabularies
    reference_versions: Mapping[str, int]
    expected_scope: str = REPOSITORY_SCOPE
    findings: list[Finding] = field(default_factory=list)
    references: list[RecordReference] = field(default_factory=list)

    def report(self, check_id: str, message: str) -> None:
        self.findings.append(Finding(check_id, self.path, message))


@dataclass(frozen=True)
class RatificationMark:
    """A member's approval: of a record (`ratified`) or of a permission (such as a review configuration's)."""

    member_uuid: str
    capability: str
    grant: Mapping[str, Any] | None
    ratified_on: datetime.date
    source: str | None
    stated_at: datetime.datetime | None = None
    covered_as: Mapping[str, Any] | None = None


def mark_problems(mark: Any, capability: str | None) -> list[str]:
    """What is wrong with a mark, each as a phrase; empty when it is well formed.

    `{member_uuid, capability, ratified_on, source}`; in a workspace also `grant` and `covered_as`, together. A mark made by the
    member stating the approval to an agent holds `stated_at` (the statement's time, in UTC) in place of `source`; signing
    later proves it. No mark names a session or keeps the member's words.
    """
    allowed = {*RATIFIED_FIELDS, RATIFIED_GRANT_FIELD, RATIFIED_SOURCE_FIELD, RATIFIED_STATEMENT_FIELD, RATIFIED_COVERAGE_FIELD}
    if isinstance(mark, dict) and (retired := [name for name in RETIRED_MARK_FIELDS if name in mark]):
        return [f"{', '.join(retired)} is no longer recorded: a mark keeps no words of the approval;{OLDER_SHAPE_HINT}"]
    if not isinstance(mark, dict) or not set(RATIFIED_FIELDS) <= set(mark) or not set(mark) <= allowed:
        return [
            f"holds exactly {', '.join(RATIFIED_FIELDS)}; in a workspace, {RATIFIED_GRANT_FIELD} with {RATIFIED_COVERAGE_FIELD}; "
            f"and {RATIFIED_SOURCE_FIELD}, "
            f"or for a stated approval {RATIFIED_STATEMENT_FIELD}"
        ]
    problems = []
    if uuid_version(mark["member_uuid"]) != 4:
        problems.append("member_uuid must be the member's lowercase version 4 UUID")
    if not isinstance(mark["capability"], str) or not CAPABILITY_PATTERN.match(mark["capability"]):
        problems.append("capability names one capability (lowercase words joined by hyphens)")
    elif capability is not None and mark["capability"] != capability:
        problems.append(f"capability must be `{capability}`, not `{mark['capability']}`")
    has_grant = RATIFIED_GRANT_FIELD in mark
    grant = mark.get(RATIFIED_GRANT_FIELD)
    if has_grant and grant is None:
        problems.append(f"grant is left out when the mark names none, never null;{OLDER_SHAPE_HINT}")
    elif has_grant and (grant_problem := _reference_object_problem(grant, {GRANT_KIND: GRANT_UUID_VERSION}, ())):
        problems.append(f"grant is a reference object to a grant that {grant_problem}")
    elif has_grant != (RATIFIED_COVERAGE_FIELD in mark):
        problems.append(f"{RATIFIED_COVERAGE_FIELD} is recorded exactly when the mark names a grant")
    elif grant is not None:
        problems.extend(covered_as_problems(mark[RATIFIED_COVERAGE_FIELD]))
    ratified_on = as_date(mark["ratified_on"])
    if ratified_on is None:
        problems.append("ratified_on must be a date (YYYY-MM-DD)")
    stated = RATIFIED_STATEMENT_FIELD in mark
    if stated and RATIFIED_SOURCE_FIELD in mark:
        problems.append(f"a stated approval records {RATIFIED_STATEMENT_FIELD}, not {RATIFIED_SOURCE_FIELD}")
    elif not stated and RATIFIED_SOURCE_FIELD not in mark:
        problems.append(f"{RATIFIED_SOURCE_FIELD} names where the member signed, unless the approval was stated")
    elif RATIFIED_SOURCE_FIELD in mark and (problem := source_problem(mark[RATIFIED_SOURCE_FIELD])):
        problems.append(f"{RATIFIED_SOURCE_FIELD} {problem}")
    if stated:
        problems.extend(_statement_problems(mark[RATIFIED_STATEMENT_FIELD], ratified_on))
    return problems


def _statement_problems(raw_stated_at: Any, ratified_on: datetime.date | None) -> list[str]:
    stated_at = as_aware_time(raw_stated_at)
    if stated_at is None:
        return [f"stated_at must be a date and time in UTC (ISO 8601, {UTC_TIME_EXAMPLE})"]
    if ratified_on is not None and stated_at.astimezone(datetime.UTC).date() != ratified_on:
        return ["stated_at falls on ratified_on, both in UTC"]
    return []


def ratification_mark(mark: dict[str, Any]) -> RatificationMark:
    """The mark as a value; call only on a mark `mark_problems` found nothing wrong with."""
    stated_at = as_aware_time(mark.get("stated_at"))
    ratified_on = as_date(mark["ratified_on"])
    if ratified_on is None:
        raise ValueError("ratification_mark needs a mark mark_problems accepted")
    return RatificationMark(
        mark["member_uuid"],
        mark["capability"],
        mark.get(RATIFIED_GRANT_FIELD),
        ratified_on,
        mark.get(RATIFIED_SOURCE_FIELD),
        stated_at,
        mark.get(RATIFIED_COVERAGE_FIELD),
    )


def _check_mark(context: _RecordContext, mark: Any) -> None:
    for problem in mark_problems(mark, context.kind.signed_by):
        context.report("RATIFICATION_MARK", f"ratified: {problem}")


def _check_references(context: _RecordContext, declared: FieldDeclaration, value: Any) -> None:
    if declared.field_type == "references" and (not isinstance(value, list) or not value):
        context.report("REFERENCE_OBJECT", f"{declared.name} is a non-empty list of reference objects")
        return
    entries = [value] if declared.field_type == "reference" else value
    for position, entry in enumerate(entries, start=1):
        problem = _reference_object_problem(entry, context.reference_versions, context.kind.reference_keys)
        label = declared.name if declared.field_type == "reference" else f"{declared.name} entry {position}"
        if problem:
            context.report("REFERENCE_OBJECT", f"{label}: a reference object {problem}")
            continue
        if declared.reference_kinds and entry["record_kind"] not in declared.reference_kinds:
            context.report("REFERENCE_OBJECT", f"{label}: {declared.name} names only records of kind {', '.join(declared.reference_kinds)}")
            continue
        if declared.name == "revises" and "section" not in entry and "part" not in entry:
            context.report("REFERENCE_OBJECT", f"{label}: a revision names the part it changes, with section or part")
        context.references.append(_as_reference(declared.name, entry))


def _slugs_problem(value: Any) -> str | None:
    if not isinstance(value, list) or not value or not all(isinstance(item, str) and SLUG_PATTERN.match(item) for item in value):
        return "must be a non-empty list of slugs"
    return None if len(set(value)) == len(value) else "lists each slug once"


def _value_problem(context: _RecordContext, declared: FieldDeclaration, value: Any) -> str | None:
    field_type = declared.field_type
    if field_type == "text":
        return None if is_text(value) else "must be one line of text"
    if field_type == "date":
        return None if as_date(value) is not None else "must be a date (YYYY-MM-DD)"
    if field_type == "time":
        return None if _is_time(value) else "must be a date and time (ISO 8601)"
    if field_type == "scope":
        if value == context.expected_scope:
            return None
        if context.expected_scope == REPOSITORY_SCOPE:
            return f"must be `{REPOSITORY_SCOPE}` for a record at the repository's own home"
        return f"must be `{context.expected_scope}`, the slug of the standard module the record sits in"
    if field_type == "flag":
        return None if value is True else "is `true` when present; leave it out otherwise"
    if field_type == "slugs":
        return _slugs_problem(value)
    if field_type == "vocabulary":
        allowed = context.vocabularies.of(declared.vocabulary or "")
        return None if value in allowed else f"`{value}` is not in registry:{declared.vocabulary} ({', '.join(sorted(allowed))})"
    if field_type == "vocabulary_list":
        found = _vocabulary_list_problem(value, context.vocabularies.of(declared.vocabulary or ""))
        return f"{found} (registry:{declared.vocabulary})" if found else None
    if field_type == "paths":
        return None if isinstance(value, list) and value and all(map(_is_repository_path, value)) else "must list repository paths"
    if field_type == "commit":
        return None if is_full_commit(value) else "must be a full, lowercase commit hash"
    return None


def _check_field(context: _RecordContext, declared: FieldDeclaration, value: Any) -> None:
    if declared.field_type in ("reference", "references"):
        _check_references(context, declared, value)
    elif declared.field_type == "mark":
        _check_mark(context, value)
    else:
        problem = _value_problem(context, declared, value)
        if problem:
            context.report("FIELD_VALUE", f"{declared.name} {problem}")


def _check_identity(context: _RecordContext, fields: dict[str, Any], located: LocatedRecord) -> None:
    kind = context.kind
    if list(fields)[:3] != [kind.uuid_field, kind.slug_field, "title"]:
        context.report("IDENTITY_FIRST", f"a {kind.name}'s header starts {kind.uuid_field}, {kind.slug_field}, title, in that order")
    if uuid_version(fields.get(kind.uuid_field)) != kind.uuid_version:
        context.report("UUID_FORM", f"{kind.uuid_field} must be a lowercase version {kind.uuid_version} UUID minted by engine-record")
    elif located.in_dated_folders and located.folder_day != minted_on(fields[kind.uuid_field]):
        day = minted_on(fields[kind.uuid_field])
        context.report("DATED_FOLDER", f"a {kind.name} lives in the folders of the UTC day its UUID was minted, {day:%Y/%m/%d}")
    slug = fields.get(kind.slug_field)
    if slug is None:
        return
    if not isinstance(slug, str) or slug != located.expected_slug:
        context.report("SLUG_MATCHES_FILE", f"{kind.slug_field} must equal the file's name, `{located.expected_slug}`")
        return
    match = kind.slug_pattern.match(slug)
    if not match:
        form = "{YYYY-MM-DD}-{words}" if kind.slug_form == "dated-words" else "lowercase words joined by hyphens"
        context.report("SLUG_MATCHES_FILE", f"{kind.slug_field} `{slug}` does not follow the {kind.name} slug form, {form}")
        return
    if kind.slug_date_field is None:
        return
    slug_date = as_date(match.group("date"))
    if slug_date is None:
        context.report("SLUG_MATCHES_FILE", f"the date in `{slug}` is not a real date")
    elif kind.slug_date_field in fields and as_date(fields[kind.slug_date_field]) != slug_date:
        context.report("SLUG_DATE", f"{kind.slug_date_field} must equal the slug's date, {slug_date.isoformat()}")
    elif located.folder_month is not None and located.folder_month != (slug_date.year, slug_date.month):
        context.report(
            "MONTH_FOLDER", f"a {kind.name} lives in the folders of the year and month of its {kind.slug_date_field}, {slug_date:%Y/%m}"
        )


def _check_home_fields(context: _RecordContext, fields: dict[str, Any], located: LocatedRecord) -> None:
    """A record whose home names a directory after one of its fields sits in the directory its value names."""
    for name, directory in located.home_fields:
        if fields.get(name) != directory:
            context.report(
                "HOME_FIELD", f"a {context.kind.name} under `{directory}/` has {name} `{directory}`, so it sits where its {name} says"
            )


def _check_allowed(context: _RecordContext, fields: dict[str, Any]) -> None:
    kind = context.kind
    missing = [name for name in kind.required_fields if name not in fields]
    unknown = [name for name in fields if name not in kind.allowed_field_set and name != RECORD_SCHEMA_VERSION_FIELD]
    if missing:
        context.report("FIELDS_ALLOWED", f"missing fields: {', '.join(missing)}")
    if unknown:
        context.report(
            "FIELDS_ALLOWED", f"fields not allowed on a {kind.name}: {', '.join(unknown)} (allowed: {', '.join(kind.allowed_fields)})"
        )
    for group in kind.required_one_of:
        if len([name for name in group if name in fields]) != 1:
            context.report("FIELDS_ALLOWED", f"a {kind.name} holds exactly one of {', '.join(group)}")


def _check_schema_version(context: _RecordContext, fields: dict[str, Any]) -> None:
    """The record states the version of its kind's schema it was written to: a version the kind has had, and its current
    one unless the record is still to be migrated (decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations)."""
    kind = context.kind
    current = kind.record_schema_version
    if RECORD_SCHEMA_VERSION_FIELD not in fields:
        context.report(
            "RECORD_SCHEMA_VERSION",
            f"states no {RECORD_SCHEMA_VERSION_FIELD}; a record written before versions existed is at 1: run `{MIGRATE_COMMAND}`",
        )
        return
    stated = fields[RECORD_SCHEMA_VERSION_FIELD]
    if not is_schema_version(stated) or stated > current:
        context.report(
            "RECORD_SCHEMA_VERSION",
            f"{RECORD_SCHEMA_VERSION_FIELD} `{stated}` is no version of the {kind.name} schema, which runs from 1 to {current}",
        )
    elif stated < current:
        context.report(
            "RECORD_SCHEMA_BEHIND",
            f"written to version {stated} of the {kind.name} schema, which is at {current}: migrate it with `{MIGRATE_COMMAND}`",
        )


def _check_bare_values(context: _RecordContext, fields: dict[str, Any]) -> None:
    """A field named for one kind holds the bare value; `kind:` belongs to prose."""
    for name, value in fields.items():
        if not name.endswith(SINGLE_KIND_FIELD_SUFFIXES):
            continue
        values = value if isinstance(value, list) else [value]
        prefixed = [item for item in values if isinstance(item, str) and _KIND_PREFIX.match(item)]
        if prefixed:
            context.report("BARE_VALUE", f"{name} is named for its kind, so it holds the bare value: drop the prefix from {prefixed[0]}")


def _check_no_template_guidance(context: _RecordContext, front_matter_text: str) -> None:
    """A record carries only the fields it uses; its template's guidance comments are dropped when it is made."""
    guidance = [line for line in front_matter_text.splitlines() if line.startswith("#")]
    if guidance:
        context.report(
            "TEMPLATE_GUIDANCE",
            f"front matter keeps {len(guidance)} comment line(s) from its template, first `{guidance[0]}`: drop them",
        )


def _check_title(context: _RecordContext, fields: dict[str, Any], body: str) -> None:
    main_headings = headings(body, 1)
    if len(main_headings) != 1:
        context.report("TITLE_MATCHES_H1", f"a record has exactly one H1; found {len(main_headings)}")
    elif "title" in fields and fields["title"] != main_headings[0]:
        context.report("TITLE_MATCHES_H1", f"title must equal the H1, `{main_headings[0]}`")


def _section_bodies(body: str) -> dict[str, list[str]]:
    bodies: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in lines_outside_fences(body):
        if line.startswith("## "):
            current = bodies.setdefault(line[3:].strip(), [])
        elif line.startswith("# "):
            current = None
        elif current is not None:
            current.append(line)
    return bodies


def _check_sections(context: _RecordContext, body: str) -> None:
    kind = context.kind
    if not kind.sections:
        return
    order = kind.sections + kind.optional_sections
    present = [heading for heading in dict.fromkeys(headings(body, 2)) if heading in order]
    if [heading for heading in present if heading in kind.sections] != list(kind.sections) or present != sorted(present, key=order.index):
        optional = f" (then, when known: {', '.join(kind.optional_sections)})" if kind.optional_sections else ""
        context.report("SECTIONS", f"a {kind.name} has these sections, in order: {', '.join(kind.sections)}{optional}")
        return
    bodies = _section_bodies(body)
    for section, marker in kind.section_markers:
        if not any(marker in line for line in bodies.get(section, [])):
            context.report("SECTIONS", f"the {section} section holds a `{marker}` line")


DECISION_KIND = "decision"
# The kinds whose every record is a standard; a registry is one unless it is an index.
STANDARD_KINDS = frozenset({"guideline", "pattern"})
GOVERNED_BY_FIELD = "governed_by"
RELATED_RECORDS_FIELD = "related_records"


def _check_standard_governance(context: _RecordContext, fields: dict[str, Any]) -> None:
    """A guideline's or a pattern's `governed_by` names only Decisions, and once the record is at its kind's current schema
    it names every Decision it holds in its header there, not in `related_records`
    (decision:2026-12-09-each-relationship-is-a-typed-header-field). A record still to be migrated is left to
    RECORD_SCHEMA_BEHIND, since the migration moves its Decisions."""
    if context.kind.name not in STANDARD_KINDS:
        return
    migrated = fields.get(RECORD_SCHEMA_VERSION_FIELD) == context.kind.record_schema_version
    for reference in context.references:
        if reference.field == GOVERNED_BY_FIELD and reference.record_kind != DECISION_KIND:
            context.report(
                "STANDARD_GOVERNED_BY_KIND",
                f"governed_by names {reference.record_kind} `{reference.record_title}`: a {context.kind.name}'s governed_by "
                "names only Decisions (artifact-types/registry.md § Guideline, § Pattern)",
            )
        elif reference.field == RELATED_RECORDS_FIELD and reference.record_kind == DECISION_KIND and migrated:
            context.report(
                "STANDARD_DECISION_FIELD",
                f"related_records names Decision `{reference.record_title}`: a {context.kind.name} names the Decisions that "
                "govern it in governed_by, and only cites in its text one its kind's governed_by already names "
                "(artifact-types/registry.md § Guideline, § Pattern)",
            )


DECISION_FORM_FIELD = "decision_form"
OPTIONS_SECTION = "Options Considered"
DIRECTIVE_FORM = "directive"
DIRECTIVE_LINE = "No alternative was weighed: this Decision records a directive."


def decision_form_problem(form: str, options_lines: list[str]) -> str | None:
    """What a Decision's Options Considered lacks for the form it declares (`weighed` when it declares none): a weighed
    Decision names at least two options under `###` headings, and a directive holds the fixed line and nothing else, so a
    review can tell an instruction from a choice whose options went missing."""
    content = [line.strip() for line in options_lines if line.strip()]
    if form == DIRECTIVE_FORM:
        if content != [DIRECTIVE_LINE]:
            return f"a directive's {OPTIONS_SECTION} holds only the line `{DIRECTIVE_LINE}`"
        return None
    if sum(1 for line in content if line.startswith("### ")) < 2:
        return (
            f"a weighed Decision's {OPTIONS_SECTION} names at least two options, each under a ### heading; "
            f"one that weighed no alternative declares `{DECISION_FORM_FIELD}: {DIRECTIVE_FORM}`"
        )
    return None


def _check_decision_form(context: _RecordContext, fields: dict[str, Any], body: str) -> None:
    if context.kind.name != DECISION_KIND or OPTIONS_SECTION not in context.kind.sections:
        return
    form = fields.get(DECISION_FORM_FIELD, "weighed")
    if not isinstance(form, str):
        return  # FIELD_VALUE reports it
    bodies = _section_bodies(body)
    if OPTIONS_SECTION not in bodies:
        return  # SECTIONS reports the missing section
    problem = decision_form_problem(form, bodies[OPTIONS_SECTION])
    if problem is not None:
        context.report("DECISION_FORM", problem)


def _uuids(references: list[RecordReference], field_name: str) -> tuple[str, ...]:
    return tuple(reference.record_uuid for reference in references if reference.field == field_name)


def _strings(value: Any) -> tuple[str, ...]:
    return tuple(item for item in value if isinstance(item, str)) if isinstance(value, list) else ()


def _summary(context: _RecordContext, fields: dict[str, Any], body: str) -> RecordSummary | None:
    kind = context.kind
    record_uuid, slug = fields.get(kind.uuid_field), fields.get(kind.slug_field)
    if not isinstance(record_uuid, str) or not isinstance(slug, str):
        return None
    mark_failed = any(finding.check_id == "RATIFICATION_MARK" for finding in context.findings)
    return RecordSummary(
        path=context.path,
        kind_name=kind.name,
        cited_as=kind.cited_as,
        slug=slug,
        record_uuid=record_uuid,
        title=fields["title"] if is_text(fields.get("title")) else None,
        references=tuple(context.references),
        relationships=Relationships(**{name: _uuids(context.references, name) for name in RELATIONSHIP_FIELDS}),
        sealed=kind.is_sealed,
        ratified="ratified" in fields and not mark_failed,
        decided_on=as_date(fields.get(kind.slug_date_field)) if kind.slug_date_field else None,
        headings=frozenset(line.lstrip("#").strip() for line in lines_outside_fences(body) if line.startswith("#")),
        sources=_mark_sources(fields.get("ratified")),
        stated_paths=tuple(
            (declared.name, path)
            for declared in kind.fields
            if declared.field_type == "paths" and declared.name not in PATHS_MAY_BE_GONE
            for path in _strings(fields.get(declared.name))
        ),
        mark=fields["ratified"] if "ratified" in fields and not mark_failed else None,
        scope=fields["scope"] if isinstance(fields.get("scope"), str) else None,
        concerns=_strings(fields.get("concerns")),
        read_at_commit=fields.get(READ_AT_COMMIT_FIELD) if is_full_commit(fields.get(READ_AT_COMMIT_FIELD)) else None,
        standing=fields["standing"] if isinstance(fields.get("standing"), str) else None,
    )


def _mark_sources(mark: Any) -> tuple[str, ...]:
    return (mark["source"],) if isinstance(mark, dict) and is_text(mark.get("source")) else ()


def check_record(
    path: str,
    located: LocatedRecord,
    text: str,
    vocabularies: Vocabularies,
    reference_versions: Mapping[str, int],
    check_title: bool = True,
) -> RecordCheckResult:
    """Every check on one record. `check_title` is False for a record the change under review leaves untouched."""
    split = split_front_matter(text)
    if split.front_matter_text is None:
        return RecordCheckResult([Finding("FRONT_MATTER", path, "a record starts with YAML front matter between --- lines")], None)
    parsed = parse_front_matter(split.front_matter_text)
    if parsed.fields is None:
        return RecordCheckResult([Finding("FRONT_MATTER", path, f"front matter does not parse: {parsed.error}")], None)
    fields = parsed.fields
    context = _RecordContext(
        path=path,
        kind=located.kind,
        vocabularies=vocabularies,
        reference_versions=reference_versions,
        expected_scope=located.expected_scope,
    )

    _check_identity(context, fields, located)
    _check_home_fields(context, fields, located)
    _check_allowed(context, fields)
    _check_schema_version(context, fields)
    for declared in located.kind.fields:
        if declared.name in fields and declared.field_type not in ("uuid", "slug"):
            _check_field(context, declared, fields[declared.name])
    _check_bare_values(context, fields)
    _check_standard_governance(context, fields)
    for where in times_not_in_utc(fields):
        context.report("TIME_IN_UTC", not_in_utc_message(where))
    _check_no_template_guidance(context, split.front_matter_text)
    if check_title:
        _check_title(context, fields, split.body)
    _check_sections(context, split.body)
    _check_decision_form(context, fields, split.body)
    return RecordCheckResult(context.findings, _summary(context, fields, split.body))


def check_engine_identity(path: str, identity: Any) -> list[Finding]:
    if not isinstance(identity, dict):
        return [Finding("ENGINE_IDENTITY", path, "the engine identity file is a YAML mapping")]
    findings: list[Finding] = []
    optional = (STANDARDS_SLOTS_FIELD, STANDARDS_DEFAULT_BUNDLE_FIELD)
    fields = list(identity)
    trailing = [field for field in fields if field in optional]
    if (
        [field for field in fields if field not in optional] != list(ENGINE_FIELDS)
        or fields[len(ENGINE_FIELDS) :] != trailing
        or (trailing != [field for field in optional if field in trailing])
    ):
        findings.append(
            Finding("ENGINE_IDENTITY", path, f"fields, in this order: {', '.join(ENGINE_FIELDS)}, then optionally {', '.join(optional)}")
        )
    if STANDARDS_SLOTS_FIELD in identity:
        findings.extend(Finding("ENGINE_IDENTITY", path, problem) for problem in standards_slot_problems(identity[STANDARDS_SLOTS_FIELD]))
    if STANDARDS_DEFAULT_BUNDLE_FIELD in identity:
        findings.extend(
            Finding("ENGINE_IDENTITY", path, problem) for problem in default_bundle_problems(identity[STANDARDS_DEFAULT_BUNDLE_FIELD])
        )
    if uuid_version(identity.get("engine_uuid")) != ENGINE_UUID_VERSION:
        findings.append(Finding("ENGINE_IDENTITY", path, f"engine_uuid must be a lowercase version {ENGINE_UUID_VERSION} UUID"))
    slug = identity.get("engine_slug")
    if not isinstance(slug, str) or not SLUG_PATTERN.match(slug):
        findings.append(Finding("ENGINE_IDENTITY", path, "engine_slug is lowercase words joined by hyphens"))
    for text_field in ("engine_name", "engine_purpose"):
        if not is_text(identity.get(text_field)):
            findings.append(Finding("ENGINE_IDENTITY", path, f"{text_field} must be one line of text"))
    version = identity.get("engine_version")
    if not isinstance(version, str) or not re.match(r"^\d+\.\d+\.\d+$", version):
        findings.append(Finding("ENGINE_IDENTITY", path, "engine_version is a quoted MAJOR.MINOR.PATCH string"))
    if not isinstance(identity.get("produced_result_kinds"), list):
        findings.append(Finding("ENGINE_IDENTITY", path, "produced_result_kinds is a list (empty until the engine rules a result kind)"))
    return findings


def _slug_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and SLUG_PATTERN.match(item) for item in value)


def _run_log_commit_problem(name: str, value: Any) -> str | None:
    return None if is_full_commit(value) else f"{name} must be a full, lowercase commit hash"


def _run_log_lint_problem(lint: Any) -> str | None:
    if not isinstance(lint, dict) or set(lint) != {"findings"} or not isinstance(lint["findings"], dict):
        return "lint holds findings: a mapping of check ID to count (empty when clean)"
    counts = lint["findings"]
    if not all(
        isinstance(check, str) and isinstance(count, int) and not isinstance(count, bool) and count > 0 for check, count in counts.items()
    ):
        return "lint.findings maps each check ID to a positive count"
    return None


def _run_log_guardrails_problem(guardrails: Any, version: int) -> str | None:
    since_version_two = {"reasons", "findings"} if version >= 2 else set()
    keys = {"ran", "not_applicable", "not_blocking"} | since_version_two
    required = {"ran", "not_applicable"} | since_version_two
    if not isinstance(guardrails, dict) or not required <= set(guardrails) <= keys:
        reasons = ", reasons, findings" if version >= 2 else ""
        return f"guardrails holds ran, not_applicable{reasons} and, optionally, not_blocking"
    if not all(_slug_list(guardrails[key]) for key in guardrails if key not in ("reasons", "findings")):
        return "guardrails.ran, guardrails.not_applicable and guardrails.not_blocking are lists of guardrail slugs"
    if not set(guardrails.get("not_blocking", [])) <= set(guardrails["ran"]):
        return "guardrails.not_blocking lists only guardrails that ran"
    if version >= 2:
        reasons = guardrails["reasons"]
        if not isinstance(reasons, dict) or set(reasons) != {*guardrails["ran"], *guardrails["not_applicable"]}:
            return "guardrails.reasons gives each guardrail that ran or was not applicable, and only those, its reason"
        if not all(is_text(reason) for reason in reasons.values()):
            return "guardrails.reasons gives each reason in one line"
        return _findings_problem(guardrails["findings"], guardrails["ran"], "guardrails.findings")
    return None


def _findings_problem(findings: Any, ran: list[str], where: str) -> str | None:
    """Each guardrail that ran, and only those, with its reviewers' findings by verdict class."""
    if not isinstance(findings, dict) or set(findings) != set(ran):
        return f"{where} gives each guardrail that ran, and only those, its findings by verdict class"
    problems = [_counts_problem(counts, VERDICT_CLASSES, f"{where}.{slug}") for slug, counts in findings.items()]
    return next((problem for problem in problems if problem), None)


def _counts_problem(counts: Any, fields: tuple[str, ...], where: str) -> str | None:
    if not isinstance(counts, dict) or set(counts) != set(fields):
        return f"{where} holds exactly {', '.join(fields)}"
    if not all(isinstance(value, int) and not isinstance(value, bool) and value >= 0 for value in counts.values()):
        return f"{where} counts are whole numbers"
    return None


def _run_log_turns_problem(turns: Any, turn_classes: frozenset[str]) -> str | None:
    """A reviewer's `turns_by_class`: per class of `registry:turn-classes`, its turns and those that followed its own class."""
    if not isinstance(turns, dict) or not turns or not set(turns) <= turn_classes:
        return "turns_by_class maps classes of registry:turn-classes to their counts"
    for name, counts in turns.items():
        problem = _counts_problem(counts, RUN_LOG_TURN_FIELDS, f"turns_by_class.{name}")
        if problem:
            return problem
        if not counts["turns"] > 0 or counts["in_a_row"] >= counts["turns"]:
            return f"turns_by_class.{name} counts at least one turn, and fewer turns in a row than turns"
    return None


def _run_log_reviewer_problem(entry: Any, turn_classes: frozenset[str]) -> str | None:
    if not isinstance(entry, dict) or not set(RUN_LOG_REVIEWER_FIELDS) <= set(entry) <= {
        *RUN_LOG_REVIEWER_FIELDS,
        *RUN_LOG_REVIEWER_OPTIONAL_FIELDS,
    }:
        return f"holds {', '.join(RUN_LOG_REVIEWER_FIELDS)} and, optionally, effort, reading and turns_by_class"
    if not isinstance(entry["guardrail"], str) or not SLUG_PATTERN.match(entry["guardrail"]):
        return "guardrail is the slug of the guardrail it reviewed for"
    if not all(is_text(entry[name]) for name in ("agent_type", "model", "effort") if name in entry):
        return "agent_type, model and effort are one line each"
    if "reading" in entry:
        reading = entry["reading"]
        if not isinstance(reading, dict) or set(reading) != set(RUN_LOG_READING_KINDS):
            return f"reading holds exactly {', '.join(RUN_LOG_READING_KINDS)}"
        problems = [_counts_problem(reading[kind], RUN_LOG_READING_FIELDS, f"reading.{kind}") for kind in RUN_LOG_READING_KINDS]
        if any(problems):
            return next(problem for problem in problems if problem)
    if "turns_by_class" in entry and (problem := _run_log_turns_problem(entry["turns_by_class"], turn_classes)):
        return problem
    counted = {name: entry[name] for name in RUN_LOG_REVIEWER_FIELDS if name not in ("guardrail", "agent_type", "model")}
    return _counts_problem(counted, tuple(counted), "its counts")


def _run_log_measured_cost_problem(cost: dict[str, Any], change_known: bool, turn_classes: frozenset[str]) -> str | None:
    """A measured cost from schema version 2: per reviewer and in total, each kind of token apart, with cache reads, and
    what each reviewer read and spent its turns on where the run's change is known (every run log; a backfill given it)."""
    allowed = {"measured", "totals", "reviewers", "closed_questions", "domain", "phases"}
    if not {"measured", "totals", "reviewers"} <= set(cost) <= allowed:
        return "a measured cost holds measured, totals, reviewers and, optionally, closed_questions, domain and phases"
    problem = _counts_problem(cost["totals"], RUN_LOG_TOKEN_COUNTS, "cost.totals")
    if problem:
        return problem
    if cost["totals"]["cache_read_tokens"] == 0:
        return "cost.totals counts no cache reads: its reviewers were not found, so the run is not measured"
    if not isinstance(cost["reviewers"], list) or not cost["reviewers"]:
        return "cost.reviewers lists each reviewer"
    for number, entry in enumerate(cost["reviewers"], start=1):
        problem = _run_log_reviewer_problem(entry, turn_classes)
        if not problem and change_known and not {"reading", "turns_by_class"} <= set(entry):
            problem = "reading and turns_by_class are required: what the reviewer read, by kind, and its turns, by class"
        if problem:
            return f"cost.reviewers entry {number}: {problem}"
    return None


def _run_log_v2_problems(record: dict[str, Any], run_passes: frozenset[str], turn_classes: frozenset[str]) -> list[str | None]:
    """What schema version 2 adds: what changed, whether it is a re-run, the kernel that ran, and the cost, each required;
    time when measured."""
    required = ("reviewed_since", "reviewed_head", "run_pass", "change_size", "kernel_commit", "cost")
    missing = [name for name in required if name not in record]
    if missing:
        return [f"schema version {RUN_LOG_SCHEMA_VERSION} requires {', '.join(missing)}"]
    rerun = record["run_pass"] == RUN_LOG_RERUN_PASS
    cost = record["cost"]
    measured = isinstance(cost, dict) and cost.get("measured") is True
    return [
        None if record["run_pass"] in run_passes else f"run_pass `{record['run_pass']}` is not in registry:run-passes",
        None
        if rerun == ("rerun_of_run_log_uuid" in record)
        else f"rerun_of_run_log_uuid is given exactly when run_pass is {RUN_LOG_RERUN_PASS}",
        None
        if "rerun_of_run_log_uuid" not in record or uuid_version(record["rerun_of_run_log_uuid"]) == RUN_LOG_UUID_VERSION
        else f"rerun_of_run_log_uuid is a lowercase version {RUN_LOG_UUID_VERSION} UUID",
        _counts_problem(record["change_size"], RUN_LOG_CHANGE_SIZE_FIELDS, "change_size"),
        None if measured or cost == {"measured": False} else "cost is a measured cost, or exactly {measured: false}",
        _run_log_measured_cost_problem(cost, change_known=True, turn_classes=turn_classes) if measured else None,
        None if measured == ("time" in record) else "time is given exactly when the cost is measured",
        _counts_problem(record["time"], RUN_LOG_TIME_FIELDS, "time") if measured and "time" in record else None,
    ]


def _run_log_catch_problem(entry: Any) -> str | None:
    if not isinstance(entry, dict) or set(entry) != {"by", "class", "note"}:
        return "holds exactly by, class, note"
    if not isinstance(entry["by"], str) or not SLUG_PATTERN.match(entry["by"]):
        return "by names the guardrail or lint check that caught it"
    if entry["class"] not in VERDICT_CLASSES:
        return f"class is one of {', '.join(VERDICT_CLASSES)}"
    return None if is_text(entry["note"]) else "note is one line"


def _run_log_name_problem(file_name: str, ran_at: Any, run_log_uuid: Any) -> str | None:
    moment = as_aware_time(ran_at)
    if moment is None:
        return f"ran_at is a time in UTC ({UTC_TIME_EXAMPLE})"
    match = RUN_LOG_FILE_NAME.match(file_name)
    utc = moment.astimezone(datetime.UTC)
    if match is None or (match["date"], match["time"], match["uuid"]) != (utc.date().isoformat(), utc.strftime("%H%M"), run_log_uuid):
        return "the file is named {YYYY-MM-DD}-{HHMM}-{branch-slug}-{run-log-uuid}.yaml, by ran_at in UTC, then run_log_uuid"
    return None


RUN_LOG_PHASES = ("first_pass", "guardrails", "rework")
RUN_LOG_PHASE_FIELDS = ("fresh_tokens", "cache_read_tokens", "requests")


def _run_log_cost_problem(cost: Any) -> str | None:
    if not isinstance(cost, dict):
        return "cost is a mapping, or left out when not measured"
    if "domain" in cost and not is_text(cost["domain"]):
        return "cost.domain is one line: the engine's slug, or kernel"
    phases = cost.get("phases")
    if phases is None:
        return None
    if not isinstance(phases, dict) or set(phases) != set(RUN_LOG_PHASES):
        return f"cost.phases holds exactly {', '.join(RUN_LOG_PHASES)}"
    for phase, counts in phases.items():
        if not isinstance(counts, dict) or set(counts) != set(RUN_LOG_PHASE_FIELDS):
            return f"cost.phases.{phase} holds exactly {', '.join(RUN_LOG_PHASE_FIELDS)}"
        if not all(isinstance(value, int) and not isinstance(value, bool) and value >= 0 for value in counts.values()):
            return f"cost.phases.{phase} counts are whole numbers"
    return None


def check_run_log_backfill(
    path: str,
    record: Any,
    run_log_uuid_by_name: Mapping[str, str],
    turn_classes: frozenset[str] = frozenset(),
    ran_by_name: Mapping[str, list[str]] | None = None,
) -> list[Finding]:
    """A backfill beside a run log: named as the log it adds to, which it names; the kernel commit that wrote it; a measured
    cost and its time and, where counted, the findings of each guardrail the log says ran; nothing else."""
    if not isinstance(record, dict):
        return [Finding("RUN_LOG", path, "a run log backfill is a YAML mapping")]
    expected = ["run_log_backfill_uuid", RECORD_SCHEMA_VERSION_FIELD, *RUN_LOG_BACKFILL_FIELDS[1:]]
    if list(record) not in (expected, expected[:-1]):
        return [Finding("RUN_LOG", path, f"a run log backfill holds exactly {', '.join(expected)} (the last optional), in that order")]
    name = path.rsplit("/", 1)[-1]
    cost = record["cost"]
    problems = [
        None
        if uuid_version(record["run_log_backfill_uuid"]) == RUN_LOG_UUID_VERSION
        else f"run_log_backfill_uuid is a lowercase version {RUN_LOG_UUID_VERSION} UUID",
        None
        if record[RECORD_SCHEMA_VERSION_FIELD] == RUN_LOG_BACKFILL_SCHEMA_VERSION
        else f"{RECORD_SCHEMA_VERSION_FIELD} is {RUN_LOG_BACKFILL_SCHEMA_VERSION}",
        None
        if run_log_uuid_by_name.get(name) == record["backfills_run_log_uuid"]
        else "it is named as the run log it adds to, whose run_log_uuid backfills_run_log_uuid gives",
        None if record["backfilled"] is True else "backfilled is true",
        None
        if isinstance(record["backfilled_on"], datetime.date) and not isinstance(record["backfilled_on"], datetime.datetime)
        else "backfilled_on is a date",
        _run_log_commit_problem("backfilled_at_kernel_commit", record["backfilled_at_kernel_commit"]),
        (
            _run_log_measured_cost_problem(cost, change_known=False, turn_classes=turn_classes)
            if isinstance(cost, dict) and cost.get("measured") is True
            else "cost is a measured cost"
        ),
        _counts_problem(record["time"], RUN_LOG_TIME_FIELDS, "time"),
        _findings_problem(record["findings"], (ran_by_name or {}).get(name, []), "findings") if "findings" in record else None,
    ]
    return [Finding("RUN_LOG", path, problem) for problem in problems if problem]


def check_run_log(path: str, record: Any, vocabularies: Vocabularies) -> list[Finding]:
    """One run log (`guideline:review-battery` § Run Log), by the schema version it states; one that states none is at 1."""
    if not isinstance(record, dict):
        return [Finding("RUN_LOG", path, "a run log is a YAML mapping")]
    keys = list(record)
    if not keys or keys[0] != "run_log_uuid":
        return [Finding("RUN_LOG", path, "run_log_uuid comes first")]
    version = record.get(RECORD_SCHEMA_VERSION_FIELD, 1)
    if not is_schema_version(version) or version > RUN_LOG_SCHEMA_VERSION:
        return [Finding("RUN_LOG", path, f"{RECORD_SCHEMA_VERSION_FIELD} is a run log schema version, 1 to {RUN_LOG_SCHEMA_VERSION}")]
    allowed = (*RUN_LOG_REQUIRED_FIELDS, *RUN_LOG_OPTIONAL_FIELDS, RECORD_SCHEMA_VERSION_FIELD)
    since_version_two = ("run_pass", "rerun_of_run_log_uuid", "kernel_commit", "change_size", "time")
    missing = [name for name in RUN_LOG_REQUIRED_FIELDS if name not in record]
    unknown = [name for name in keys if name not in allowed or (version < 2 and name in since_version_two)]
    if missing or unknown:
        return [Finding("RUN_LOG", path, f"missing fields {missing or 'none'}; fields not on its allow-list {unknown or 'none'}")]
    battery_modes = vocabularies.of("battery-modes")
    problems = [
        None
        if uuid_version(record["run_log_uuid"]) == RUN_LOG_UUID_VERSION
        else f"run_log_uuid is a lowercase version {RUN_LOG_UUID_VERSION} UUID",
        _run_log_name_problem(path.rsplit("/", 1)[-1], record["ran_at"], record["run_log_uuid"]),
        None if is_text(record["branch"]) else "branch is one line",
        None if record["mode"] in battery_modes else f"mode `{record['mode']}` is not in registry:battery-modes",
        *(_run_log_commit_problem(name, record[name]) for name in ("reviewed_head", "reviewed_since", "kernel_commit") if name in record),
        _run_log_lint_problem(record["lint"]),
        _run_log_guardrails_problem(record["guardrails"], version),
        *(_run_log_v2_problems(record, vocabularies.of("run-passes"), vocabularies.of("turn-classes")) if version >= 2 else ()),
        None if "cost" not in record or version >= 2 else _run_log_cost_problem(record["cost"]),
    ]
    catches = record.get("catches", [])
    if not isinstance(catches, list):
        problems.append("catches is a list")
    else:
        problems += [
            f"catches entry {n}: {problem}" for n, entry in enumerate(catches, start=1) if (problem := _run_log_catch_problem(entry))
        ]
    return [Finding("RUN_LOG", path, problem) for problem in problems if problem] + [
        Finding("TIME_IN_UTC", path, not_in_utc_message(where)) for where in times_not_in_utc(record)
    ]
