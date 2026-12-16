"""What a check reports."""

from dataclasses import dataclass

CHECK_IDS = (
    # The declaration of the record kinds
    "EXTENSION_DECLARATION",
    "KIND_TEMPLATE",
    "VOCABULARY_EXTENSION",
    "DATE_FIELD_SUFFIX",
    "FIELD_COLLISION",
    "RELATIONSHIP_FIELD_NAME",
    # A standard module's manifest, in the repository that holds the standard module
    "MODULE_MANIFEST",
    "BUNDLE_MANIFEST",
    "MODULE_REQUIRES",
    "MODULE_DEPTH",
    "MODULE_CLASSIFICATION",
    "STATEMENT_CITATION",
    "FACET_REGISTRY",
    "FACET_MANIFEST",
    # One record
    "FRONT_MATTER",
    "UNRECOGNIZED_RECORD",
    "KIND_REPOSITORY",
    "CONTENT_OUTSIDE_KINDS",
    "OWNED_FILE_IN_FOLDER",
    "IDENTITY_FIRST",
    "UUID_FORM",
    "SLUG_MATCHES_FILE",
    "SLUG_DATE",
    "DATED_FOLDER",
    "MONTH_FOLDER",
    "HOME_FIELD",
    "FIELDS_ALLOWED",
    "RECORD_SCHEMA_VERSION",
    "RECORD_SCHEMA_BEHIND",
    "FIELD_VALUE",
    "BARE_VALUE",
    "REFERENCE_OBJECT",
    "RATIFICATION_MARK",
    "TIME_IN_UTC",
    "TEMPLATE_GUIDANCE",
    "TITLE_MATCHES_H1",
    "SECTIONS",
    "DECISION_FORM",
    "STANDARD_GOVERNED_BY_KIND",
    # Records together
    "UUID_UNIQUE",
    "SLUG_UNIQUE",
    "REFERENCE_RESOLVES",
    "REFERENCE_TITLE",
    "SECTION_RESOLVES",
    "REGISTRY_SYNC",
    "STANDARD_BACKED",
    "DRAFT_AFTER_RATIFICATION",
    "RELATION_TARGET",
    "RELATION_ORDER",
    "RELATION_ACYCLIC",
    "ONE_SUCCESSOR",
    "RELATION_ENDED",
    "SUPERSESSION_ACCOUNTED",
    # Principles and what rests on them
    "DECISION_PRINCIPLES",
    "TENSION_PAIR",
    "TENSION_UNDECLARED",
    "PRINCIPLE_ENDED",
    # Any scanned file
    "REF_RESOLVES",
    "REF_FORMER_NAME",
    "RELATION_IN_PROSE",
    "DATE_BESIDE_REFERENCE",
    "BARE_SLUG",
    "LINK_RESOLVES",
    "SECRET_SHAPE",
    "FORBIDDEN_TERM",
    "ENGINE_IDENTITY",
    "WORKSPACE_IDENTITY",
    # Members, grants and the chain behind every mark
    "MEMBER_STATUS",
    "MEMBER_KEYS",
    "GRANT_STATEMENTS",
    "GRANT_ROOT",
    "GRANT_EXPIRY",
    "GRANT_CHAIN",
    "GRANT_MISSING",
    "GRANT_UNRESOLVED",
    "CONFIGURATION_DESCRIBED",
    "GROUP_CONFIGURATION",
    # Terms an engine overrides in its own registries/terms.md
    "TERM_OVERRIDABLE",
    "TERM_OVERRIDE",
    "CONFLICT_MARKER",
    # A Change's sign-off: a member's signature, or the guardrail's pass where none is required
    "CHANGE_SIGN_OFF",
    "CHANGE_COVERS",
    "CHANGE_UNSIGNED",
    "CHANGE_REQUEST_LINK",
    "CHANGE_PATHS_POLICY",
    "CHANGE_CONFORMS_TO",
    # A range of commits and the Changes they name (`engine-lint commits`; guideline:changes-and-commits § The Checks)
    "CHANGE_COMMIT_TRAILED",
    "CHANGE_TRAILER_RESOLVES",
    "CHANGE_HAS_COMMITS",
    "CHANGE_RECORDS_IN_COMMITS",
    "CHANGE_RANGE_UNRESOLVED",
    "CHANGE_PATHS_MATCH_SQUASH",
    "CHANGE_SQUASH_ALLOWED",
    "CHANGE_REVIEWED",
    # Assumptions and waivers (guideline:assumptions-objections-and-waivers)
    "ASSUMPTION_GATE",
    "WAIVER_TARGET",
    "WAIVER_LAPSED",
    "WAIVED",
    # The review battery's run logs
    "RUN_LOG",
    "PROCEDURE",
    "PROCEDURE_RUN",
    # Versions, citations and shapes
    "READ_AT_COMMIT",
    "READ_AT_UNCHECKED",
    "TABLE_ORDER",
    "SHAPE_CURRENT",
)

# Checks that report rather than block unless the lint configuration says otherwise.
DEFAULT_SEVERITIES = {
    "GRANT_MISSING": "warning",
    # A clone outside the group (a public repository's contributor) cannot reach the private workspace that holds the
    # grants, so the grants are not checkable there; that is reported, never a failure.
    "GRANT_UNRESOLVED": "notice",
    "CHANGE_UNSIGNED": "warning",
    # A lapsed waiver no longer applies, so the finding it covered is reported again in its own right.
    "WAIVER_LAPSED": "warning",
    "READ_AT_UNCHECKED": "warning",
    # A record behind its kind's schema is still read; it warns until it is migrated
    # (decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations).
    "RECORD_SCHEMA_BEHIND": "warning",
    # An overridden term's phrase is reported where it appears so it can be replaced, without failing lint
    # (decision:2026-11-26-record-kinds-are-extended-by-declaration).
    "TERM_OVERRIDE": "warning",
    # About four in ten sentences it flags state no relation a field should carry, so it advises
    # (decision:2026-12-06-the-context-tool-answers-record-questions-whole).
    "RELATION_IN_PROSE": "warning",
    # A standard left draft after the Decisions behind it are ratified; a warning a waiver may override, never a block
    # (decision:2026-11-27-drafts-warn-at-merge-and-no-migration-edits-sealed-records).
    "DRAFT_AFTER_RATIFICATION": "warning",
}

# A notice is reported and never fails, even under --strict: something to see, not something wrong.
SEVERITIES = ("blocking", "warning", "notice", "off")
# Checks that report a notice unless `.engine-lint.yaml` sets them otherwise; every other check is blocking.
NOTICE_CHECK_IDS = frozenset({"WAIVED", "MODULE_DEPTH", "DECISION_PRINCIPLES", "TENSION_UNDECLARED", "PRINCIPLE_ENDED"})
# Checks that fail closed: `.engine-lint.yaml` cannot lower them below blocking, since what they keep out (a workspace's
# records, personal data among them, in an engine or the kernel) must never pass on a configuration choice.
# A range of commits that cannot be read whole is never judged as if it were empty (CHANGE_RANGE_UNRESOLVED).
FAIL_CLOSED_CHECK_IDS = frozenset({"KIND_REPOSITORY", "CHANGE_RANGE_UNRESOLVED"})


@dataclass(frozen=True)
class Finding:
    check_id: str
    path: str
    message: str
