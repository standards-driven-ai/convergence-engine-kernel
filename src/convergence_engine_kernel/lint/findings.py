"""What a check reports."""

from dataclasses import dataclass

CHECK_IDS = (
    # The declaration of the document kinds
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
    # One document
    "FRONT_MATTER",
    "UNRECOGNIZED_DOCUMENT",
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
    "DOCUMENT_SCHEMA_VERSION",
    "DOCUMENT_SCHEMA_BEHIND",
    "FIELD_VALUE",
    "SCOPE_RESOLVES",
    "BARE_VALUE",
    "REFERENCE_OBJECT",
    "RATIFICATION_MARK",
    "MARK_CORRECTION",
    "SOURCE_UNEDITED",
    "TIME_IN_UTC",
    "TEMPLATE_GUIDANCE",
    "EMPTY_OPTIONAL_FIELD",
    "TITLE_MATCHES_H1",
    "SECTIONS",
    "DECISION_FORM",
    "STANDARD_GOVERNED_BY_KIND",
    # Documents together
    "UUID_UNIQUE",
    "SLUG_UNIQUE",
    "REFERENCE_RESOLVES",
    "REFERENCE_TITLE",
    "SECTION_RESOLVES",
    "REGISTRY_SYNC",
    "DOCUMENT_INDEXED",
    "STANDARD_BACKED",
    "STORED_STANDING",
    "RELATION_TARGET",
    "RELATION_ORDER",
    "RELATION_ACYCLIC",
    "ONE_SUCCESSOR",
    "RELATION_ENDED",
    "SUPERSESSION_ACCOUNTED",
    # Principles and what rests on them
    "DECISION_PRINCIPLES",
    "PRINCIPLE_PLACEMENT",
    "TENSION_PAIR",
    "PRINCIPLES_STAND_ALONE",
    "TENSION_REQUIRES",
    "TENSION_UNDECLARED",
    "PRINCIPLE_ENDED",
    # Any scanned file
    "REF_RESOLVES",
    "REF_FORMER_NAME",
    "RELATION_IN_PROSE",
    "DATE_BESIDE_REFERENCE",
    "BARE_SLUG",
    "LINK_RESOLVES",
    "OWN_FILE_BY_PATH",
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
    "CHANGE_SCOPE",
    # A range of commits and the Changes they name (`engine-lint commits`; guideline:changes-and-commits § The Checks)
    "CHANGE_COMMIT_TRAILED",
    "CHANGE_TRAILER_RESOLVES",
    "CHANGE_HAS_COMMITS",
    "CHANGE_DOCUMENTS_IN_COMMITS",
    "CHANGE_RANGE_UNRESOLVED",
    "CHANGE_PATHS_MATCH_SQUASH",
    "CHANGE_SQUASH_ALLOWED",
    "CHANGE_LANDED_BY_MERGE",
    "CHANGE_REVIEWED",
    "CHANGED_PART_BACKED",
    "ASSUMPTION_TRAILER_RESOLVES",
    "ASSUMPTION_TRAILER_RELIED_ON",
    "ASSUMPTION_TRAILER_REPAIR",
    "ASSUMPTION_LIVE_KEPT",
    "ASSUMPTION_OVERTURN_ASKED",
    "ASSUMPTION_FILL",
    "ASSUMPTION_STANDARDS_GAP",
    # An agent definition's own fields, as engine-harness install reads them (pattern:agent-definition-source)
    "AGENT_DEFINITION",
    "WRITTEN_BY",
    "BRIEF_STORED",
    "BRIEF_REUSED",
    "KNOWN_MODELS",
    "ATTESTATION",
    "ATTESTATION_UNSIGNED",
    "OBJECTION_RAISED",
    # Assumptions and waivers (guideline:assumptions-objections-and-waivers)
    "ASSUMPTION_GATE",
    "ASSUMPTION_OVERTURN",
    "ASSUMPTION_GAP_IN",
    "ASSUMPTION_OWNER_MATCH",
    "ASSUMPTION_SUPERSEDED_ACCEPTED",
    "LOSSES_IF_WRONG",
    "ASK_AGENT_VIEW",
    "ASK_ANSWERED",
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
    "CITATION_VERSION",
    "CITATION_PENDING",
    "CITATION_UNRESOLVED",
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
    # An attestation backs backfilled documents only once its member signs it; until then it is pending, as a Change is.
    "ATTESTATION_UNSIGNED": "warning",
    # A brief cited again is a candidate definition, for a person to consider (guideline:harness-support § What Made a Document).
    "BRIEF_REUSED": "notice",
    # A lapsed waiver no longer applies, so the finding it covered is reported again in its own right.
    "WAIVER_LAPSED": "warning",
    "READ_AT_UNCHECKED": "warning",
    # A pending version is real information while its Change is open, and work to do once it merges; never a block
    # (decision:2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change).
    "CITATION_PENDING": "warning",
    # A document behind its kind's schema is still read; it warns until it is migrated
    # (decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations).
    "DOCUMENT_SCHEMA_BEHIND": "warning",
    # An overridden term's phrase is reported where it appears so it can be replaced, without failing lint
    # (decision:2026-11-26-document-kinds-are-extended-by-declaration).
    "TERM_OVERRIDE": "warning",
    # About four in ten sentences it flags state no relation a field should carry, so it advises
    # (decision:2026-12-06-the-context-tool-answers-document-questions-whole).
    "RELATION_IN_PROSE": "warning",
}

# A notice is reported and never fails, even under --strict: something to see, not something wrong.
SEVERITIES = ("blocking", "warning", "notice", "off")
# Checks that report a notice unless `.engine-lint.yaml` sets them otherwise; every other check is blocking.
NOTICE_CHECK_IDS = frozenset({"WAIVED", "MODULE_DEPTH", "DECISION_PRINCIPLES", "TENSION_UNDECLARED", "PRINCIPLE_ENDED"})
# Checks that fail closed: `.engine-lint.yaml` cannot lower them below blocking, since what they keep out (a workspace's
# documents, personal data among them, in an engine or the kernel) must never pass on a configuration choice.
# A range of commits that cannot be read whole is never judged as if it were empty (CHANGE_RANGE_UNRESOLVED).
# A standard never merges without a Decision that backs it (STANDARD_BACKED;
# decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it).
FAIL_CLOSED_CHECK_IDS = frozenset({"KIND_REPOSITORY", "CHANGE_RANGE_UNRESOLVED", "STANDARD_BACKED"})


@dataclass(frozen=True)
class Finding:
    check_id: str
    path: str
    message: str
