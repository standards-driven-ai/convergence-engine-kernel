---
change_uuid: 01a27cea-d51e-7049-a4e2-bff71a935a29
change_slug: grants-name-the-engine-that-recorded-a-change
title: "A grant's within names the engines that recorded a Change"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
covers_documents: [{document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, effect: altered}, {document_uuid: df0731d6-9815-4fff-81a7-3670e888ae7b, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
conforms_to:
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification", version: v1+935a29}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A grant's within names the engines that recorded a Change

## Change

A grant statement's `within` may name `recorded_by_engine_uuids`, matched against the Change's `recorded_by_engine_uuid`; a mark keeps that engine in `covered_as`, and `["*"]` covers any engine's Change and never a person's own. The Change's engine is read from the `engine_uuid` of its `recorded_by` since `change:a-record-names-what-made-it`; the grant key and the mark's `covered_as` key keep their names. In the same request, the guideline states a statement's `within` keys by the scope Decision's names, `standard_module_uuids` and `scope_kinds`, a standard module being matched by the UUID the record's scope names (`change:a-records-scope-names-what-it-governs-or-is-about`); one Change alters that guideline in the request, so its text is carried here. And only a `within` key left out holds everywhere: an empty key, or an empty `within`, is refused (`GRANT_STATEMENTS`), the grant chain reads an empty key as covering nothing, and the step `grants-leave-out-empty-narrowing` removes empty keys at a pin move (`decision:2026-12-28-only-an-omitted-narrowing-key-holds-everywhere`, added here).

The guideline's `governed_by` names `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-wrote-it`, which rules the new key. Its § Ratifying a Record also drops the manual step of setting the standards a Decision backs from `draft` to `active`, and the warning for a missed one: they come into force with the Decision's mark, their standing computed from it (`change:a-living-standard-takes-its-standing-from-its-decisions`); one Change alters this guideline in the request, so that text is carried here.

Later in the same request, § Signed Statements states that a field naming a member as the one who did or supplied something, declared `attested_by_named_member` (such as `recorded_by` in its member form), counts only under that member's signed statement, as a mark does; the mechanism is `change:a-member-named-as-actor-counts-only-under-their-signed-statement`, and one Change alters this guideline in the request, so its text is carried here.

The guideline's `governed_by` names, in `backs_section`, the Decisions this request adds for each part it changed (`CHANGED_PART_BACKED`): § Ratifying a Record by `decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it` and `decision:2026-12-23-a-documents-scope-names-the-part-of-the-repository-it-governs-or-is-about`, and § Signed Statements by `decision:2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement`.

## Rationale

The maintainer asked for the `ratify-change` capability to reach the Changes an engine records, wherever they live, without authority over the engine's own repository. The new key sits beside the other `within` keys of a grant statement and follows their whole-value wildcard rule. The maintainer also ruled that only an omitted key means everywhere, since an empty list read as its opposite; removing one changes no grant's reach under the rule it replaces, so the grant kind keeps its schema version (`guideline:shapes-and-migrations` § Changing a Shape, 5).

## Consequences

A grant may give authority over an engine's work in members' workspaces. A grant with an empty `within` key fails lint until migrated. Lint does not yet warn on a broad `recorded_by_engine_uuids` held by a non-root (`backlog:change-and-commit-deferrals`).
