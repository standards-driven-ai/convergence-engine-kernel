---
decision_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de
decision_slug: 2026-12-09-each-relationship-is-a-typed-header-field
title: "Each relationship a record states is a typed header field of its own, never a References section"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [vocabulary, documentation, sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T09:00:00Z"}
extends:
  - {record_kind: decision, record_uuid: 4d7229b9-2472-443f-993e-95e54033cedc, record_title: "Every record carries its own kind's identity fields"}
  - {record_kind: decision, record_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d, record_title: "The context tool answers questions about a record whole, and the review battery uses it"}
related_records:
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks"}
related_paths: [src/convergence_engine_kernel/declarations.py, src/convergence_engine_kernel/lint/checks.py, src/convergence_engine_kernel/context_retrieval/relations.py]
---

# Each relationship a record states is a typed header field of its own, never a References section

## Challenge Statement

Standards brought into the engines from earlier documents ended in a References section: a list of other documents, sometimes by name, sometimes by link, saying nothing of how each relates to the record. A design record states many relationships of different meanings. An endpoint specification serves screens, realizes acceptance criteria, and reads and writes item schemas; a reader, a reviewer or an agent needs to follow one of those, not all of them at once. A name in a list cannot be followed by a tool, and a link says only that something is related.

The kernel already reads typed links. A kind declares a `reference` or `references` field, optionally limited by `reference_kinds`, holding reference objects (`decision:2026-11-25-record-header-and-identity-fields`); lint checks each entry's kind, UUID, title and section; and `engine-context-retrieval` indexes every such field as a link under the field's name (`decision:2026-12-06-the-context-tool-answers-record-questions-whole`). What was missing was the rule that every relationship takes this form, a check that keeps the prose form out, and a way to follow one named relationship rather than every citation. `trace` followed every link out of a record to a depth or within a glob, so a question such as "which screens does this endpoint serve, and what do they realize" had no direct answer.

A sweep of the kernel, the standards repository and the four engines at their default branches on 2026-12-09 found no References, See also or Related section in any record, so the rule can take effect before such sections are written.

## Decision

- **Each relationship is a field of its own.** A kind declares one header field for each relationship its records state with other records, named for what the relationship is (`serves_screens`, `realizes_acceptance_criteria`, `reads_item_schemas`, `writes_item_schemas`), never a generic name. It is a `reference` field for one record or `references` for several, holding reference objects `{record_kind, record_uuid, record_title}` with an optional `section`, and names the kinds it may point to in `reference_kinds`.
- **The kind's declarer declares the field**: the kernel for a kernel kind; a standard module or an engine, in its own `record-kinds.yaml`, for the kind it declares.
- **Lint checks every entry**: the kind is allowed, the record resolves, the title matches and a section is a heading of it (`REFERENCE_OBJECT`, `REFERENCE_RESOLVES`, `REFERENCE_TITLE`, `SECTION_RESOLVES`, as before).
- **No record lists related records in a section.** A heading below the title named References, See also, Related (alone or with records, decisions, standards, guidelines, documents, reading, work or links), Further reading, Links or Cross-references is reported (`RELATION_SECTION`, blocking), and a kind that declares such a section is refused (`EXTENSION_DECLARATION`). An entry that states a relationship moves to its field; one that a field, `related_records` or the record's text already names is dropped.
- **`related_records` keeps only records cited without a relationship of their own.**
- **The context tool follows a relationship by name**: `trace <subject> --follow <field>` (repeatable) follows only those fields, to their end or to `--depth`, and refuses a field no kind in force declares as a link.
- The rules are `artifact-types/registry.md` § The Record Header, rule 11; `guideline:record-kind-standard` § What Every Kind Meets, 7; and `guideline:finding-context` § Rules, 5.

## Rationale

The perspective that decided this is that a relationship is data, and data has a name that says what it holds (`decision:2026-11-25-record-header-and-identity-fields`). A reference object in a field named for the relationship tells a reader, a check and a query three things a list entry cannot: which record, which kind, and what the record is to it. Once the relationship has a name, lint can refuse an entry of the wrong kind, the context tool can follow just that relationship, and a change to a screen can be traced to every endpoint that serves it by asking `cited-by` and reading the relation name.

Each other option fails on one of those three. A generic `references` field makes every entry followable but says nothing of what it is, so a reader still opens each record to learn why it is there, and the context tool can follow only all of them at once. Prose citations in a References section are resolved by lint and indexed by the tool, but as citations in a section, with no relation and no kind limit, and the section drifts from the header that `related_records` already holds. Requiring the field before the content arrives costs nothing now: no record in the six repositories holds such a section, and a blocking check stops one being added unnoticed.

The heading check is a list of names, which a deny-list always is; a heading that only starts like one (`### References to the pinned kernel (chosen)`, `## Sources`) passes, so the check misses a list under a heading it does not know, and a review catches it.

**When to revisit:** when a relationship needs more than a reference object carries (an ordering, a weight, a note per entry), or when a kind needs a relationship whose target kinds cannot be listed in advance; or when an engine needs a relationship field on a kind it does not declare.

## Options Considered

### A typed header field per relationship, declared on the kind, and no References section (chosen)

Every relationship is a `reference` or `references` field named for it, limited by `reference_kinds`; `RELATION_SECTION` reports a References, See also or Related section; `trace --follow` follows a named field.

**Advantages**

- The relationship's meaning travels with it, in the field's name, into lint, the index and every query.
- Lint refuses an entry of a kind the relationship does not allow, which a list cannot express.
- A reader can follow one relationship (`trace --follow serves_screens`) instead of every citation, and see from the other end which records point at one (`cited-by`, which names the field).
- Builds on what exists: reference fields, `reference_kinds`, the reference checks and the index's link table; the new code is one check, one declaration rule and one option.

**Disadvantages**

- A kind gains a field for each relationship, so its declaration and template grow, and each new relationship needs a declaration change before a record can use it.
- The heading check is a list of names, and misses a list under a heading it does not know.

### A generic `references` field on every kind

One field, holding reference objects, replaces every References section.

**Advantages**

- One field to declare, once, for every kind; nothing to name per relationship.
- Every entry resolves and is followable.

**Disadvantages**

- Says nothing of what each entry is to the record: a reader opens every one to learn why it is listed.
- No kind limit per relationship, so an endpoint's screens and its item schemas cannot be checked apart.
- The context tool can follow only all of them at once; it duplicates `related_records` in all but name.

### Keep References sections, with resolved citations

A record keeps a References section, and each entry is a backticked `kind:slug` that lint resolves (`REF_RESOLVES`) and the tool indexes as a citation.

**Advantages**

- No change to any declaration; readers see the list where they expect it.
- Each entry is checked and indexed already.

**Disadvantages**

- The relationship is unnamed, and no kind limit applies.
- The section and the header's `related_records` drift apart, and nothing says which is authoritative.
- A name that is not backticked, or a link to a document, is neither checked nor followed.

## Consequences

- Kernel tools: lint gains `RELATION_SECTION`, and `EXTENSION_DECLARATION` refuses a kind declaring such a section; `engine-context-retrieval trace` gains `--follow`. An engine, the standards repository and a workspace receive both with their next kernel pin.
- A kind that needs a relationship declares a field for it in the same change as the first record that uses it; a design kind such as an endpoint specification declares its relationship fields when it is admitted.
- A declaration adds kinds and never fields to a kind another declares, so an engine cannot yet give a kernel kind a relationship field only it uses; that waits on `backlog:a-relationship-field-on-a-kind-another-declares`.
- Records that carry References sections, in work not yet merged, move each entry to a field or drop it before they merge.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
