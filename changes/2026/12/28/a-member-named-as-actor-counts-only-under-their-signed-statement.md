---
change_uuid: 01a2bddb-a275-7774-bb9b-9664bedaa983
change_slug: a-member-named-as-actor-counts-only-under-their-signed-statement
title: "A field naming a member as actor counts only under that member's signed statement"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
covers_documents: [{document_uuid: 9ebdf23f-a631-44a4-bcfc-675d342788bf, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification", section: "Signed Statements", version: v1+935a29}
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "The Document Header", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A field naming a member as actor counts only under that member's signed statement

## Change

A kind declares a field that names a member as the one who did or supplied something with `attested_by_named_member: true` in `record-kinds.yaml`: a uuid field ending `_by_member_uuid`, or a structure field naming the member under `member_uuid`; any other field or value is refused (`EXTENSION_DECLARATION`). Where such a field is new, changed or removed, the statement coverage behind marks requires a statement signed by the member it names, and by the member it named before when that differs or it is removed, so `engine-review gate` refuses the request without one and `engine-record sign-statement` covers the record. The kernel declares it on `recorded_by` of the Assumption, the Change, the objection and the backlog item; the agent form names no member and needs nothing. `record-kinds.yaml`'s header states the key. `decision:2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement` is added.

`guideline:members-and-grants` § Signed Statements and `artifact-types/registry.md` § The Document Header, rule 10, and § What Made a Document say the same; one Change alters each of those records in this pull request, so that text is carried by `change:grants-name-the-engine-that-recorded-a-change` and `change:a-change-names-its-request-and-recording-engine`.

## Rationale

The request ruled that the member form of `recorded_by` counts only when that member signed a statement for it, to guard against forgery, and that the rule extends to any field naming a member as actor, the standards repository's `supplied_by_member_uuid` among them, through a mechanism other repositories' kinds can adopt (MEM-1). The statement a member signs for a mark is reused unchanged, so the gate's checks of signature, keys, digests, chain and replay apply as they stand (`guideline:members-and-grants` § Signed Statements). The key sits on the field, as the other field keys do (`artifact-types/registry.md` § The Document Header), and its uuid form follows rule 10's actor-field suffix. The sweep of the kernel's member fields is in the Decision.

## Consequences

Kinds declared elsewhere adopt the guard by adding the key; the standards repository's use case does so at its pin move. No record changes shape, so no migration step is needed. In an official repository the gate does not apply, so nothing changes there.
