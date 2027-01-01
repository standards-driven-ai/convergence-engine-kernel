---
change_uuid: 01a2c0d3-4404-77a1-9ba4-6ecafd8795f9
change_slug: every-record-of-an-indexed-kind-is-listed
title: "Every record of an indexed kind is listed, its index created where missing, and lint reports one no index lists"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [repository-structure]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 3e878ef1-712c-4782-b683-981eaaf6279c, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3e81f040-7705-4ef7-bfac-20cf26673242, document_title: "The Standard for a Document Kind", section: "What Every Kind Meets", version: v1+509997}
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Every record of an indexed kind is listed, its index created where missing, and lint reports one no index lists

## Change

`decision:2026-12-29-every-document-of-an-indexed-kind-is-listed` is added. A kind's declaration may say `indexed: true`, refused unless the kind is Markdown and its last home starts with a named directory (`EXTENSION_DECLARATION`); its index is `registry.md` in that directory. The kernel declares the Decision, registry, guardrail, guideline, pattern, checklist, fact, principle, tension, member and grant kinds indexed. `engine-record new` lists a record of an indexed kind only, in its own index, its standard module's own, or its module's section of the repository's index, and creates the index where it is missing: from the scaffold's template where it has one, else from the new `templates/records/index-registry.template.md`; at the repository's top for a module inside a repository, at the module's root for a module that is its own repository. It adds a record of the repository's own to the last table before the first module section, where it used to add it to the index's last table, a module's. The guardrail index's own creation step gives way to the general one. Lint gains `RECORD_INDEXED`, reporting a record of an indexed kind that no index lists, except under an index the lint configuration names, which `REGISTRY_SYNC` keeps; `REGISTRY_SYNC` now reads a module's section of such an index as listing that module's records, and an indexed kind's index at the root or a module's root counts as an index, not a standard (`STANDARD_BACKED`).

The rules are written by the Changes that alter their records in this pull request: `artifact-types/registry.md` § Registry, § Kinds and § Checklist by `change:a-change-names-its-request-and-recording-engine`, and `guideline:document-kind-standard` § What Every Kind Meets and § Reading Declarations by `change:records-cite-others-in-typed-fields`.

**The indexes derived from the declarations.** `index_registries` leaves `.engine-lint.yaml`: `RecordKinds.index_registries` gives each indexed kind's index from its declaration, lint keeps each one held at the root in step (`REGISTRY_SYNC`) and leaves a missing one's records to `RECORD_INDEXED`, and `engine-lint commits`, `engine-versions` and `engine-record retitle` read the same derivation. The migration step `lint-configuration-without-index-registries` removes the key, its value's lines and its comment; `engine-migrate` ran it over the kernel's lint configuration, and the engine repository template and the lint benchmark drop the key. The Decision's point 3, revisit and Consequences say so. Tests: each indexed kind naming its index; a root index no configuration named kept in step; a missing root index leaving its records to `RECORD_INDEXED`; the key now refused as unknown; the step's fixtures, every shape of its value, and a nested key of the same name left alone.

## Rationale

The request ruled that a record no index lists is never written: where the index is missing it is created with the row, and lint names any record still unlisted; and that the module-section layout the tools already write is documented, backed by a draft Decision. Which kinds are indexed is declared once, on the kind, following `guideline:document-kind-standard` § What Every Kind Meets, so a Change or a backlog item gets no index and an engine's own kind opts in the same way. The Decision follows `guideline:writing-documents` § Decisions. The declaration key is optional and no record's shape changes, so no record kind's schema rises and no migration step is needed; the kernel's own records were already all listed, and lint reports none.

## Consequences

A repository holding records of an indexed kind with no index, such as the standards repository's principles or a workspace's facts, has `RECORD_INDEXED` findings at its next pin move and adds the index and rows then. An engine or standard module whose own kind relied on a row being added where its index happened to exist declares `indexed: true`.
