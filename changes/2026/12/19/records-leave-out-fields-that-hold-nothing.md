---
change_uuid: 01a28d92-7088-7473-a8c5-06df41136a42
change_slug: records-leave-out-fields-that-hold-nothing
title: "Records leave out fields that hold nothing"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [vocabulary, guardrails]
covers_documents: [{document_uuid: 21ae2058-2913-4cf6-af43-bb775503f00b, effect: added}, {document_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, effect: altered}, {document_uuid: 53e27b18-c0e1-46d7-938e-f050b7b20cbe, effect: added}, {document_uuid: 62d97dc8-313b-4c57-b0cc-53a01ca8cdce, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
conforms_to:
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "The Document Header", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Records leave out fields that hold nothing

## Change

A record leaves out every top-level header field that holds nothing, and a required field always holds a value. One function, `empty_fields.header_without_empty_fields`, is applied by every `engine-record` writer, the Change writer included; lint refuses an empty optional field (`EMPTY_OPTIONAL_FIELD`) and treats a required field holding nothing as missing (`FIELDS_ALLOWED`); and the migration step `leave-out-empty-fields` removes such fields from record headers, never templates, without raising `record_schema_version`. `guideline:shapes-and-migrations` states that such a step changes no meaning, and, in § Migrating, that a reviewer's agent definition is rewritten by `engine-review write-reviewers` in a pin move while the step `agent-definitions-as-records` turns a hand-written one into a record, the one step that mints a UUID (`change:agent-definitions-are-living-records`). One Change alters that guideline in the request, so two more alterations are carried here: § Changing a Shape, rule 1, binds once the kernel is released, and before release lets a key keep its name across a change of type made in one kernel-wide migration (`decision:2026-12-28-a-key-may-change-type-under-its-name-before-release`, added here, with `backlog:revisit-the-rename-rule`, added here, to revisit the rule itself); and § Migrating, 6, says each repository raises its own kinds a kernel shape change reaches, and adopts the new shape, at its pin move, today the structured `scope` (`decision:2026-12-23-a-documents-scope-names-the-part-of-the-repository-it-governs-or-is-about`). A fourth: § Changing a Shape, 6, and § Migrating, 6, state that `engine-migrate` raises the records of a kind the repository declares itself to that kind's version once their keys fit it, refusing one that does not, built under `change:engine-migrate-raises-a-repositorys-own-records` (`decision:2026-12-28-engine-migrate-raises-a-repositorys-own-documents-with-their-kind`). Each Decision backs its part through `backs_section` in the guideline's `governed_by`. `change:records-cite-others-in-typed-fields` also alters § Migrating, 3, in its own commits, to cover a pin move's rewritten records as `migrated`; it records that as `corrected`, since this is the guideline's altering Change in the pull request.

`guideline:shapes-and-migrations` § Migrating, 3, says a pin move's `migrated` records each gain a version and no citation of them goes out of date, carried here since this Change alters the guideline in this pull request; built under `change:a-migration-makes-a-version-and-the-tools-show-it`, with its draft `decision:2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text` named for the part in `backs_section`.

## Rationale

The steward's request carried the ruling that empty fields are removed unless there is a meaningful argument against it; an investigation found none, so the rule is enforced and migrated in the kernel. The maintainer later ruled that the rename rule binds after release only, that its trade of clarity of terms for safety be revisited once migration is proven or the kernel released, and that each repository raises its own kinds' versions and adopts the new scope shape at its pin move; both are rules of the same guideline.

## Consequences

Every record has one form for "none". An engine whose own lint requires empty keys changes it before pinning this kernel. The migration found nothing to change in the kernel itself. A repository that declares kinds with `scope` raises their versions in the pull request that moves its pin to this kernel.
