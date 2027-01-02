"""Pure checks over one document, read against its kind's declaration, and over the engine identity file."""

import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from convergence_engine_kernel.declarations import DOCUMENT_SCHEMA_VERSION_FIELD, is_schema_version
from convergence_engine_kernel.document_kinds import (
    BACKS_SECTION_FIELD,
    ENGINE_FIELDS,
    ENGINE_UUID_VERSION,
    GRANT_KIND,
    GRANT_UUID_VERSION,
    RATIFIED_CORRECTIONS_FIELD,
    RATIFIED_COVERAGE_FIELD,
    RATIFIED_FIELDS,
    RATIFIED_GRANT_FIELD,
    RATIFIED_STATEMENT_FIELD,
    READ_AT_COMMIT_FIELD,
    REFERENCE_OBJECT_FIELDS,
    REFERENCE_OBJECT_OPTIONAL_FIELDS,
    RELATIONSHIP_FIELDS,
    RETIRED_MARK_FIELDS,
    RETIRED_MARK_SOURCE_FIELD,
    RUN_LOG_FILE_NAME,
    RUN_LOG_OPTIONAL_FIELDS,
    RUN_LOG_REQUIRED_FIELDS,
    RUN_LOG_UUID_VERSION,
    SINGLE_KIND_FIELD_SUFFIXES,
    SLUG_PATTERN,
    VERDICT_CLASSES,
    DocumentKind,
    FieldDeclaration,
    LocatedDocument,
)
from convergence_engine_kernel.document_scopes import (
    REPOSITORY_WIDE_SCOPE,
    SCOPE_FIELD,
    SCOPE_KINDS_VOCABULARY,
    DocumentScope,
    StandardModuleIdentity,
    module_scope,
    parsed_scope,
    placement_problem,
    scope_shape_problem,
)
from convergence_engine_kernel.empty_fields import empty_fields
from convergence_engine_kernel.front_matter import parse_front_matter, split_front_matter
from convergence_engine_kernel.grants.model import covered_as_problems
from convergence_engine_kernel.identity import minted_on, uuid_version
from convergence_engine_kernel.lint.findings import CHECK_IDS, Finding
from convergence_engine_kernel.lint.mark_corrections import corrections_shape_problem
from convergence_engine_kernel.markdown import headings, lines_outside_fences
from convergence_engine_kernel.migrations.steps import MIGRATE_COMMAND, OLDER_SHAPE_HINT
from convergence_engine_kernel.modules.engine_slots import (
    STANDARDS_DEFAULT_BUNDLE_FIELD,
    STANDARDS_SLOTS_FIELD,
    default_bundle_problems,
    standards_slot_problems,
)
from convergence_engine_kernel.standings import Relationships
from convergence_engine_kernel.utc_times import UTC_TIME_EXAMPLE, as_aware_time, not_in_utc_message, times_not_in_utc
from convergence_engine_kernel.versions.citations import is_full_commit, version_problem

CAPABILITY_PATTERN = SLUG_PATTERN
CITATION_PATTERN = re.compile(r"^`?(?P<prefix>[a-z][a-z0-9-]*):(?P<slug>[a-z0-9][a-z0-9.-]*)`?$")
_URL = re.compile(r"^https?://\S+$")
# A session's ID or address: never part of a mark, which holds the time, the member and the words.
SESSION_REFERENCE = re.compile(r"(?i)\bsession_[0-9a-z]{6,}|/sessions?/|[?&]session(?:_?id)?=")
_KIND_PREFIX = re.compile(r"^[a-z][a-z0-9-]*:")
# A SHA-256 digest, and a finding's fingerprint (the first 12 digits of one: lint/exception_checks.py), in lowercase hex.
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
FINGERPRINT_LENGTH = 12
FINGERPRINT_PATTERN = re.compile(rf"^[0-9a-f]{{{FINGERPRINT_LENGTH}}}$")


@dataclass(frozen=True)
class Vocabularies:
    """The values of each vocabulary registry, by its slug."""

    values: Mapping[str, frozenset[str]]

    def of(self, registry_slug: str) -> frozenset[str]:
        return self.values.get(registry_slug, frozenset())


# Paths fields that may name a file no longer present: a Change names the files it deleted.
PATHS_MAY_BE_GONE = frozenset({"changed_paths"})


@dataclass(frozen=True)
class DocumentReference:
    field: str
    document_kind: str
    document_uuid: str
    document_title: str
    section: str | None = None
    part: str | None = None
    workspace_uuid: str | None = None
    version: str | None = None  # the version it read: `v{n}`, or `v{base}+{tag}` while its Change is unmerged
    backs_section: str | None = None  # on a standard's Decision: the heading of the standard's own part it backs


@dataclass(frozen=True)
class DocumentSummary:
    """What the checks across documents need to know about one document."""

    path: str
    kind_name: str
    cited_as: str
    slug: str
    document_uuid: str
    title: str | None = None
    references: tuple[DocumentReference, ...] = ()
    relationships: Relationships = field(default_factory=Relationships)
    sealed: bool = False
    ratified: bool = False
    # A sealed kind signed by no capability (a source) needs no mark: it is in force once it reaches the default branch.
    unsigned_sealed: bool = False
    decided_on: datetime.date | None = None
    headings: frozenset[str] = frozenset()
    stated_paths: tuple[tuple[str, str], ...] = ()  # (field, path) for every field the kind types `paths`
    mark: Mapping[str, Any] | None = None  # a well-formed `ratified` mark, as written
    # The scope it states, or, for a kind with no `scope` field, the one where it sits gives it; None when unreadable.
    scope: DocumentScope | None = None
    concerns: tuple[str, ...] = ()
    read_at_commit: str | None = None  # the retired result-wide read point, reported until `engine-migrate` removes it
    standing: str | None = None  # a living document's stored standing
    selected_module_slug: str | None = None  # the selected standard module it sits in; None for this repository's and the kernel's

    @property
    def in_force_once_merged(self) -> bool:
        """Whether it counts as in force once on the default branch: marked, or of a sealed kind no capability signs. Lint on a
        branch treats the branch's documents as they will be once merged."""
        return self.ratified or self.unsigned_sealed


@dataclass(frozen=True)
class DocumentCheckResult:
    findings: list[Finding]
    summary: DocumentSummary | None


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


def date_part(value: Any) -> datetime.date | None:
    """The date a date field holds, or the UTC date of a time field's moment (`assumed_at`); None for anything else."""
    date = as_date(value)
    if date is not None:
        return date
    moment = as_aware_time(value) if _is_time(value) else None
    return moment.astimezone(datetime.UTC).date() if moment is not None else None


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


def is_repository_path(value: Any) -> bool:
    return is_text(value) and not value.startswith("/") and ".." not in value.split("/") and not _URL.match(value)


def is_sha256(value: Any) -> bool:
    return isinstance(value, str) and bool(SHA256_PATTERN.match(value))


def is_fingerprint(value: Any) -> bool:
    return isinstance(value, str) and bool(FINGERPRINT_PATTERN.match(value))


def is_lint_check(value: Any) -> bool:
    """A check ID the kernel's lint registers (lint/findings.py)."""
    return isinstance(value, str) and value in CHECK_IDS


def source_problem(value: Any) -> str | None:
    """A `source` naming where something is shown (a Change's `guardrail_passed`): a URL, a repository path, or a cited
    document; never a session."""
    if not is_text(value):
        return "must name, on one line, where it is shown"
    if SESSION_REFERENCE.search(value):
        return "never names a session's ID or address"
    if _URL.match(value) or CITATION_PATTERN.match(value) or ("/" in value and is_repository_path(value)):
        return None
    return "must be a URL, a repository path, or a cited document (`kind:slug`), so it resolves"


def _vocabulary_list_problem(value: Any, allowed: frozenset[str]) -> str | None:
    if not isinstance(value, list) or not value:
        return "must be a non-empty list"
    if len(set(map(str, value))) != len(value):
        return "lists a value more than once"
    unknown = [str(item) for item in value if item not in allowed]
    return f"holds values not in its registry: {', '.join(unknown)}" if unknown else None


def reference_object_problem(entry: Any, versions: Mapping[str, int], allowed_extra: tuple[str, ...]) -> str | None:
    allowed_keys = set(REFERENCE_OBJECT_FIELDS + REFERENCE_OBJECT_OPTIONAL_FIELDS + allowed_extra)
    if isinstance(entry, dict) and READ_AT_COMMIT_FIELD in entry:
        return version_problem(entry)
    if not isinstance(entry, dict) or not set(REFERENCE_OBJECT_FIELDS) <= set(entry) or not set(entry) <= allowed_keys:
        optional = REFERENCE_OBJECT_OPTIONAL_FIELDS + allowed_extra
        return f"holds exactly {', '.join(REFERENCE_OBJECT_FIELDS)}, and optionally {', '.join(optional)}"
    document_kind, document_uuid = entry["document_kind"], entry["document_uuid"]
    if document_kind not in versions:
        return f"document_kind `{document_kind}` is not a known kind ({', '.join(versions)})"
    if uuid_version(document_uuid) != versions[document_kind]:
        return f"document_uuid must be the {document_kind}'s own lowercase version {versions[document_kind]} UUID"
    if not is_text(entry["document_title"]):
        return "document_title must be the referenced document's title, on one line"
    if "section" in entry and "part" in entry:
        return "names at most one of section and part"
    for key in ("section", "part"):
        if key in entry and not is_text(entry[key]):
            return f"{key} must be one line of text"
    if "workspace_uuid" in entry and uuid_version(entry["workspace_uuid"]) != 4:
        return "workspace_uuid must be the workspace's lowercase version 4 UUID"
    if BACKS_SECTION_FIELD in entry and (document_kind != "decision" or not is_text(entry[BACKS_SECTION_FIELD])):
        return f"{BACKS_SECTION_FIELD} names, on a Decision's entry only, one heading of this document that the Decision backs"
    return version_problem(entry)


def _as_reference(field_name: str, entry: dict[str, Any]) -> DocumentReference:
    return DocumentReference(
        field=field_name,
        document_kind=entry["document_kind"],
        document_uuid=entry["document_uuid"],
        document_title=entry["document_title"],
        section=entry.get("section"),
        part=entry.get("part"),
        workspace_uuid=entry.get("workspace_uuid"),
        version=str(entry["version"]) if "version" in entry else None,
        backs_section=str(entry[BACKS_SECTION_FIELD]) if BACKS_SECTION_FIELD in entry else None,
    )


@dataclass
class _DocumentContext:
    path: str
    kind: DocumentKind
    vocabularies: Vocabularies
    reference_versions: Mapping[str, int]
    enclosing_module: StandardModuleIdentity | None = None
    findings: list[Finding] = field(default_factory=list)
    references: list[DocumentReference] = field(default_factory=list)

    def report(self, check_id: str, message: str) -> None:
        self.findings.append(Finding(check_id, self.path, message))


@dataclass(frozen=True)
class RatificationMark:
    """A member's approval: of a document (`ratified`) or of a permission (such as a review configuration's)."""

    member_uuid: str
    capability: str
    grant: Mapping[str, Any] | None
    ratified_on: datetime.date
    stated_at: datetime.datetime
    covered_as: Mapping[str, Any] | None = None


def mark_problems(mark: Any, capability: str | None) -> list[str]:
    """What is wrong with a mark, each as a phrase; empty when it is well formed.

    `{member_uuid, capability, ratified_on, stated_at}`, `stated_at` being when the member gave the approval (stated to an
    agent or given by running the tool), in UTC; signing later proves it. In a workspace also `grant` and `covered_as`,
    together. No mark names where it was signed, names a session or keeps the member's words.
    """
    allowed = {*RATIFIED_FIELDS, RATIFIED_GRANT_FIELD, RATIFIED_COVERAGE_FIELD, RATIFIED_CORRECTIONS_FIELD}
    if isinstance(mark, dict) and (retired := [name for name in RETIRED_MARK_FIELDS if name in mark]):
        return [f"{', '.join(retired)} is no longer recorded: a mark keeps no words of the approval;{OLDER_SHAPE_HINT}"]
    if isinstance(mark, dict) and RETIRED_MARK_SOURCE_FIELD in mark:
        return [
            f"{RETIRED_MARK_SOURCE_FIELD} is no longer recorded: a mark records when the member gave the approval, in "
            f"{RATIFIED_STATEMENT_FIELD}, never where it was signed"
        ]
    if not isinstance(mark, dict) or not set(RATIFIED_FIELDS) <= set(mark) or not set(mark) <= allowed:
        return [
            f"holds exactly {', '.join(RATIFIED_FIELDS)}; in a workspace, {RATIFIED_GRANT_FIELD} with {RATIFIED_COVERAGE_FIELD}; "
            f"after a correction, {RATIFIED_CORRECTIONS_FIELD}"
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
    elif has_grant and (grant_problem := reference_object_problem(grant, {GRANT_KIND: GRANT_UUID_VERSION}, ())):
        problems.append(f"grant is a reference object to a grant that {grant_problem}")
    elif has_grant != (RATIFIED_COVERAGE_FIELD in mark):
        problems.append(f"{RATIFIED_COVERAGE_FIELD} is recorded exactly when the mark names a grant")
    elif grant is not None:
        problems.extend(covered_as_problems(mark[RATIFIED_COVERAGE_FIELD]))
    ratified_on = as_date(mark["ratified_on"])
    if ratified_on is None:
        problems.append("ratified_on must be a date (YYYY-MM-DD)")
    problems.extend(_statement_problems(mark[RATIFIED_STATEMENT_FIELD], ratified_on))
    if RATIFIED_CORRECTIONS_FIELD in mark and (correction_problem := corrections_shape_problem(mark[RATIFIED_CORRECTIONS_FIELD])):
        problems.append(correction_problem)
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
    stated_at = as_aware_time(mark.get(RATIFIED_STATEMENT_FIELD))
    ratified_on = as_date(mark["ratified_on"])
    if ratified_on is None or stated_at is None:
        raise ValueError("ratification_mark needs a mark mark_problems accepted")
    return RatificationMark(
        mark["member_uuid"],
        mark["capability"],
        mark.get(RATIFIED_GRANT_FIELD),
        ratified_on,
        stated_at,
        mark.get(RATIFIED_COVERAGE_FIELD),
    )


def _check_mark(context: _DocumentContext, mark: Any) -> None:
    for problem in mark_problems(mark, context.kind.signed_by):
        context.report("RATIFICATION_MARK", f"ratified: {problem}")


# A record cites the facts it draws on and a source only where it is about the source (decision:2027-01-02-a-record-
# cites-the-facts-it-draws-on-and-a-source-only-where-no-fact-would-serve): a field naming any kind takes a source only
# where it ends it. A field declared to name sources, a fact's `cited_sources` or a source's `supersedes`, is not open.
SOURCE_KIND_NAME = "source"
FIELD_ENDING_WHAT_IT_NAMES = "retires"


def _check_references(context: _DocumentContext, declared: FieldDeclaration, value: Any) -> None:
    if declared.field_type == "references" and (not isinstance(value, list) or not value):
        context.report("REFERENCE_OBJECT", f"{declared.name} is a non-empty list of reference objects")
        return
    entries = [value] if declared.field_type == "reference" else value
    for position, entry in enumerate(entries, start=1):
        problem = reference_object_problem(entry, context.reference_versions, context.kind.reference_keys)
        label = declared.name if declared.field_type == "reference" else f"{declared.name} entry {position}"
        if problem:
            context.report("REFERENCE_OBJECT", f"{label}: a reference object {problem}")
            continue
        if declared.reference_kinds and entry["document_kind"] not in declared.reference_kinds:
            context.report(
                "REFERENCE_OBJECT", f"{label}: {declared.name} names only documents of kind {', '.join(declared.reference_kinds)}"
            )
            continue
        if entry["document_kind"] == SOURCE_KIND_NAME and not declared.reference_kinds and declared.name != FIELD_ENDING_WHAT_IT_NAMES:
            context.report(
                "REFERENCE_OBJECT",
                f"{label}: {declared.name} names no source; a record cites a fact drawn from one, and names a source only to "
                f"end it ({FIELD_ENDING_WHAT_IT_NAMES})",
            )
            continue
        if declared.name == "revises" and "section" not in entry and "part" not in entry:
            context.report("REFERENCE_OBJECT", f"{label}: a revision names the part it changes, with section or part")
        context.references.append(_as_reference(declared.name, entry))


def _slugs_problem(value: Any) -> str | None:
    if not isinstance(value, list) or not value or not all(isinstance(item, str) and SLUG_PATTERN.match(item) for item in value):
        return "must be a non-empty list of slugs"
    return None if len(set(value)) == len(value) else "lists each slug once"


def _value_problem(context: _DocumentContext, declared: FieldDeclaration, value: Any) -> str | None:
    field_type = declared.field_type
    if field_type == "text":
        return None if is_text(value) else "must be one line of text"
    if field_type == "date":
        return None if as_date(value) is not None else "must be a date (YYYY-MM-DD)"
    if field_type == "time":
        return None if _is_time(value) else "must be a date and time (ISO 8601)"
    if field_type == "scope":
        shape = scope_shape_problem(value, context.vocabularies.of(SCOPE_KINDS_VOCABULARY))
        scope = parsed_scope(value)
        if shape is not None or scope is None:
            return shape
        return placement_problem(scope, context.kind.name, context.enclosing_module)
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
        return None if isinstance(value, list) and value and all(map(is_repository_path, value)) else "must list repository paths"
    if field_type == "path":
        return None if is_repository_path(value) else "must be one repository path"
    if field_type == "sha256":
        return None if is_sha256(value) else "must be a SHA-256 digest: 64 lowercase hex digits"
    if field_type == "fingerprint":
        return None if is_fingerprint(value) else f"must be a finding's fingerprint: {FINGERPRINT_LENGTH} lowercase hex digits"
    if field_type == "lint_check":
        return None if is_lint_check(value) else f"`{value}` is not a check ID lint registers"
    if field_type == "commit":
        return None if is_full_commit(value) else "must be a full, lowercase commit hash"
    return None


def _check_field(context: _DocumentContext, declared: FieldDeclaration, value: Any) -> None:
    if declared.field_type in ("reference", "references"):
        _check_references(context, declared, value)
    elif declared.field_type == "mark":
        _check_mark(context, value)
    else:
        problem = _value_problem(context, declared, value)
        if problem:
            context.report("FIELD_VALUE", f"{declared.name} {problem}")


def _check_identity(context: _DocumentContext, fields: dict[str, Any], located: LocatedDocument) -> None:
    kind = context.kind
    if list(fields)[:3] != [kind.uuid_field, kind.slug_field, "title"]:
        context.report("IDENTITY_FIRST", f"a {kind.name}'s header starts {kind.uuid_field}, {kind.slug_field}, title, in that order")
    if uuid_version(fields.get(kind.uuid_field)) != kind.uuid_version:
        context.report("UUID_FORM", f"{kind.uuid_field} must be a lowercase version {kind.uuid_version} UUID minted by engine-document")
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
    elif kind.slug_date_field in fields and date_part(fields[kind.slug_date_field]) != slug_date:
        context.report("SLUG_DATE", f"{kind.slug_date_field} must equal the slug's date, {slug_date.isoformat()}")
    elif located.folder_month is not None and located.folder_month != (slug_date.year, slug_date.month):
        context.report(
            "MONTH_FOLDER", f"a {kind.name} lives in the folders of the year and month of its {kind.slug_date_field}, {slug_date:%Y/%m}"
        )


def _check_home_fields(context: _DocumentContext, fields: dict[str, Any], located: LocatedDocument) -> None:
    """A document whose home names a directory after one of its fields sits in the directory its value names."""
    for name, directory in located.home_fields:
        if fields.get(name) != directory:
            context.report(
                "HOME_FIELD", f"a {context.kind.name} under `{directory}/` has {name} `{directory}`, so it sits where its {name} says"
            )


def _check_allowed(context: _DocumentContext, fields: dict[str, Any]) -> None:
    for problem in context.kind.shape_problems(fields):
        context.report("FIELDS_ALLOWED", problem)


def _check_schema_version(context: _DocumentContext, fields: dict[str, Any]) -> None:
    """The document states the version of its kind's schema it was written to: a version the kind has had, and its current
    one unless the document is still to be migrated (decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations)."""
    kind = context.kind
    current = kind.document_schema_version
    if DOCUMENT_SCHEMA_VERSION_FIELD not in fields:
        context.report(
            "DOCUMENT_SCHEMA_VERSION",
            f"states no {DOCUMENT_SCHEMA_VERSION_FIELD}; a document written before versions existed is at 1: run `{MIGRATE_COMMAND}`",
        )
        return
    stated = fields[DOCUMENT_SCHEMA_VERSION_FIELD]
    if not is_schema_version(stated) or stated > current:
        context.report(
            "DOCUMENT_SCHEMA_VERSION",
            f"{DOCUMENT_SCHEMA_VERSION_FIELD} `{stated}` is no version of the {kind.name} schema, which runs from 1 to {current}",
        )
    elif stated < current:
        context.report(
            "DOCUMENT_SCHEMA_BEHIND",
            f"written to version {stated} of the {kind.name} schema, which is at {current}: migrate it with `{MIGRATE_COMMAND}`",
        )


def _check_bare_values(context: _DocumentContext, fields: dict[str, Any]) -> None:
    """A field named for one kind holds the bare value; `kind:` belongs to prose."""
    for name, value in fields.items():
        if not name.endswith(SINGLE_KIND_FIELD_SUFFIXES):
            continue
        values = value if isinstance(value, list) else [value]
        prefixed = [item for item in values if isinstance(item, str) and _KIND_PREFIX.match(item)]
        if prefixed:
            context.report("BARE_VALUE", f"{name} is named for its kind, so it holds the bare value: drop the prefix from {prefixed[0]}")


def _check_no_template_guidance(context: _DocumentContext, front_matter_text: str) -> None:
    """A document carries only the fields it uses; its template's guidance comments are dropped when it is made."""
    guidance = [line for line in front_matter_text.splitlines() if line.startswith("#")]
    if guidance:
        context.report(
            "TEMPLATE_GUIDANCE",
            f"front matter keeps {len(guidance)} comment line(s) from its template, first `{guidance[0]}`: drop them",
        )


def _check_title(context: _DocumentContext, fields: dict[str, Any], body: str) -> None:
    main_headings = headings(body, 1)
    if len(main_headings) != 1:
        context.report("TITLE_MATCHES_H1", f"a document has exactly one H1; found {len(main_headings)}")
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


def _check_sections(context: _DocumentContext, body: str) -> None:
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
# The kinds whose every document is a standard; a registry is one unless it is an index.
STANDARD_KINDS = frozenset({"guideline", "pattern"})
GOVERNED_BY_FIELD = "governed_by"


def _check_standard_governance(context: _DocumentContext) -> None:
    """A guideline's or a pattern's `governed_by` names only Decisions (decision:2026-12-09-each-relationship-is-a-typed-header-field).
    Neither kind declares `cites_decisions`, so a Decision it names in its header is in `governed_by` (FIELDS_ALLOWED)."""
    if context.kind.name not in STANDARD_KINDS:
        return
    for reference in context.references:
        if reference.field == GOVERNED_BY_FIELD and reference.document_kind != DECISION_KIND:
            context.report(
                "STANDARD_GOVERNED_BY_KIND",
                f"governed_by names {reference.document_kind} `{reference.document_title}`: a {context.kind.name}'s governed_by "
                "names only Decisions (artifact-types/registry.md § Guideline, § Pattern)",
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


def _check_decision_form(context: _DocumentContext, fields: dict[str, Any], body: str) -> None:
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


def _uuids(references: list[DocumentReference], field_name: str) -> tuple[str, ...]:
    return tuple(reference.document_uuid for reference in references if reference.field == field_name)


def _strings(value: Any) -> tuple[str, ...]:
    return tuple(item for item in value if isinstance(item, str)) if isinstance(value, list) else ()


def _summary(context: _DocumentContext, fields: dict[str, Any], body: str) -> DocumentSummary | None:
    kind = context.kind
    document_uuid, slug = fields.get(kind.uuid_field), fields.get(kind.slug_field)
    if not isinstance(document_uuid, str) or not isinstance(slug, str):
        return None
    mark_failed = any(finding.check_id == "RATIFICATION_MARK" for finding in context.findings)
    return DocumentSummary(
        path=context.path,
        kind_name=kind.name,
        cited_as=kind.cited_as,
        slug=slug,
        document_uuid=document_uuid,
        title=fields["title"] if is_text(fields.get("title")) else None,
        references=tuple(context.references),
        relationships=Relationships(**{name: _uuids(context.references, name) for name in RELATIONSHIP_FIELDS}),
        sealed=kind.is_sealed,
        ratified="ratified" in fields and not mark_failed,
        unsigned_sealed=kind.is_sealed and kind.signed_by is None,
        decided_on=date_part(fields.get(kind.slug_date_field)) if kind.slug_date_field else None,
        headings=frozenset(line.lstrip("#").strip() for line in lines_outside_fences(body) if line.startswith("#")),
        stated_paths=tuple(
            (declared.name, path)
            for declared in kind.fields
            if declared.field_type == "paths" and declared.name not in PATHS_MAY_BE_GONE
            for path in _strings(fields.get(declared.name))
        ),
        mark=fields["ratified"] if "ratified" in fields and not mark_failed else None,
        scope=_document_scope(context, fields),
        concerns=_strings(fields.get("concerns")),
        read_at_commit=str(fields[READ_AT_COMMIT_FIELD]) if READ_AT_COMMIT_FIELD in fields else None,
        standing=fields["standing"] if isinstance(fields.get("standing"), str) else None,
    )


def _document_scope(context: _DocumentContext, fields: dict[str, Any]) -> DocumentScope | None:
    if SCOPE_FIELD in fields:
        return parsed_scope(fields[SCOPE_FIELD])
    return REPOSITORY_WIDE_SCOPE if context.enclosing_module is None else module_scope(context.enclosing_module)


def _check_no_empty_optional_fields(context: _DocumentContext, text: str) -> None:
    """A document leaves out an optional field that holds nothing (decision:2026-12-19-a-document-leaves-out-fields-that-hold-nothing);
    a required one is FIELDS_ALLOWED's."""
    required = set(context.kind.required_fields)
    for empty in empty_fields(text):
        if empty.name not in required:
            context.report("EMPTY_OPTIONAL_FIELD", f"line {empty.line}: `{empty.name}` holds nothing; leave it out, which states none")


def check_document(
    path: str,
    located: LocatedDocument,
    text: str,
    vocabularies: Vocabularies,
    reference_versions: Mapping[str, int],
    check_title: bool = True,
) -> DocumentCheckResult:
    """Every check on one document. `check_title` is False for a document the change under review leaves untouched."""
    split = split_front_matter(text)
    if split.front_matter_text is None:
        return DocumentCheckResult([Finding("FRONT_MATTER", path, "a document starts with YAML front matter between --- lines")], None)
    parsed = parse_front_matter(split.front_matter_text)
    if parsed.fields is None:
        return DocumentCheckResult([Finding("FRONT_MATTER", path, f"front matter does not parse: {parsed.error}")], None)
    fields = parsed.fields
    context = _DocumentContext(
        path=path,
        kind=located.kind,
        vocabularies=vocabularies,
        reference_versions=reference_versions,
        enclosing_module=located.enclosing_module,
    )

    _check_identity(context, fields, located)
    _check_home_fields(context, fields, located)
    _check_allowed(context, fields)
    _check_schema_version(context, fields)
    for declared in located.kind.fields:
        if declared.name in fields and declared.field_type not in ("uuid", "slug"):
            _check_field(context, declared, fields[declared.name])
    _check_bare_values(context, fields)
    _check_standard_governance(context)
    for where in times_not_in_utc(fields):
        context.report("TIME_IN_UTC", not_in_utc_message(where))
    _check_no_template_guidance(context, split.front_matter_text)
    _check_no_empty_optional_fields(context, text)
    if check_title:
        _check_title(context, fields, split.body)
    _check_sections(context, split.body)
    _check_decision_form(context, fields, split.body)
    return DocumentCheckResult(context.findings, _summary(context, fields, split.body))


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


def _run_log_guardrails_problem(guardrails: Any) -> str | None:
    if not isinstance(guardrails, dict) or not {"ran", "not_applicable"} <= set(guardrails) <= {"ran", "not_applicable", "not_blocking"}:
        return "guardrails holds ran, not_applicable and, optionally, not_blocking"
    if not all(_slug_list(guardrails[key]) for key in guardrails):
        return "guardrails.ran, guardrails.not_applicable and guardrails.not_blocking are lists of guardrail slugs"
    if not set(guardrails.get("not_blocking", [])) <= set(guardrails["ran"]):
        return "guardrails.not_blocking lists only guardrails that ran"
    return None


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


def check_run_log(path: str, document: Any, vocabularies: Vocabularies) -> list[Finding]:
    """One run log (`guideline:review-battery` § Run Log)."""
    if not isinstance(document, dict):
        return [Finding("RUN_LOG", path, "a run log is a YAML mapping")]
    keys = list(document)
    if not keys or keys[0] != "run_log_uuid":
        return [Finding("RUN_LOG", path, "run_log_uuid comes first")]
    missing = [name for name in RUN_LOG_REQUIRED_FIELDS if name not in document]
    unknown = [name for name in keys if name not in RUN_LOG_REQUIRED_FIELDS + RUN_LOG_OPTIONAL_FIELDS]
    if missing or unknown:
        return [Finding("RUN_LOG", path, f"missing fields {missing or 'none'}; fields not on its allow-list {unknown or 'none'}")]
    battery_modes = vocabularies.of("battery-modes")
    problems = [
        None
        if uuid_version(document["run_log_uuid"]) == RUN_LOG_UUID_VERSION
        else f"run_log_uuid is a lowercase version {RUN_LOG_UUID_VERSION} UUID",
        _run_log_name_problem(path.rsplit("/", 1)[-1], document["ran_at"], document["run_log_uuid"]),
        None if is_text(document["branch"]) else "branch is one line",
        None if document["mode"] in battery_modes else f"mode `{document['mode']}` is not in registry:battery-modes",
        *(_run_log_commit_problem(name, document[name]) for name in ("reviewed_head", "reviewed_since") if name in document),
        _run_log_lint_problem(document["lint"]),
        _run_log_guardrails_problem(document["guardrails"]),
        None if "cost" not in document else _run_log_cost_problem(document["cost"]),
    ]
    catches = document.get("catches", [])
    if not isinstance(catches, list):
        problems.append("catches is a list")
    else:
        problems += [
            f"catches entry {n}: {problem}" for n, entry in enumerate(catches, start=1) if (problem := _run_log_catch_problem(entry))
        ]
    return [Finding("RUN_LOG", path, problem) for problem in problems if problem] + [
        Finding("TIME_IN_UTC", path, not_in_utc_message(where)) for where in times_not_in_utc(document)
    ]
