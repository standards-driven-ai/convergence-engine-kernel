---
decision_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de
decision_slug: 2026-12-09-each-relationship-is-a-typed-header-field
title: "Each relationship a document states is a typed header field of its own"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-09
concerns: [vocabulary, documentation]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T15:30:15Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
extends:
  - {document_kind: decision, document_uuid: 4d7229b9-2472-443f-993e-95e54033cedc, document_title: "Every document carries its own kind's identity fields"}
  - {document_kind: decision, document_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, document_title: "Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks"}
  - {document_kind: decision, document_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d, document_title: "The context tool answers questions about a document whole, and the review battery uses it"}
  - {document_kind: decision, document_uuid: c20daaaf-f59e-4e03-af0f-afad49ad8acf, document_title: "Standards live in guidelines, and Decisions explain them"}
  - {document_kind: decision, document_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, document_title: "A pattern states a shape to apply, and a guideline guides how to choose"}
---

# Each relationship a document states is a typed header field of its own

## Challenge Statement

A design document states many relationships of different meanings. An endpoint specification serves screens, realizes acceptance criteria, and reads and writes item schemas; a reader, a reviewer or an agent needs to follow one of those, not all of them at once. A field that only says a document is related cannot be followed by meaning, and lint cannot say which kinds it may hold. Every relationship is to be a typed field the context tool can follow, never a generic field.

The kernel already reads typed links. A kind declares a `reference` or `references` field holding reference objects (`decision:2026-11-25-document-header-and-identity-fields`), optionally limited by `reference_kinds` (`decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them`); lint checks each entry's kind, UUID, title and section; and `engine-context-retrieval` indexes every such field as a link under the field's name (`decision:2026-12-06-the-context-tool-answers-document-questions-whole`). What was missing was the rule that every relationship takes this form, templates that show a writer each relationship a kind can state, a field for a standard's governing Decisions that lint checks, and a way to follow one named relationship rather than every citation: `trace` followed every link out of a document to a depth or within a glob.

## Decision

- **Each relationship is a field of its own.** A kind declares one header field for each relationship its documents state with other documents, named for the relationship as the holding document states it, never a generic name. A new relationship field is named as a verb phrase and the plural of the kind it points to (`serves_screens`, `realizes_acceptance_criteria`, `reads_item_schemas`, `writes_item_schemas`); an existing name such as `governed_by` is kept. It is a `reference` field for one document or `references` for several, holding reference objects `{document_kind, document_uuid, document_title}` with an optional `section`, limited by `reference_kinds` where it may name only some kinds, and checked by the existing reference checks.
- **One end states it.** The document that states the relationship holds the field, and between sealed records the later one (`decision:2026-11-26-later-documents-relate-to-earlier-ones`); the other end reads it with `cited-by`, which names the field.
- **The kind's declarer declares the field**, or, once a declaration's `field_extensions` is read (`decision:2026-11-26-document-kinds-are-extended-by-declaration`; `backlog:field-extensions-and-declared-ancestors`), the repository or standard module that needs it.
- **No generic field holds a relationship**, and **each kind's template states the reference fields its kind declares**, keyed or as a `# field:` guidance line, so a writer sees every relationship the kind's documents can state (`KIND_TEMPLATE`).
- **A guideline or a pattern names its governing Decisions in `governed_by`**, the field a registry, a guardrail and a procedure already use; no new field is added. The kernel migration step `standards-with-governed-by` moves each `related_records` entry of kind decision on a guideline or a pattern into `governed_by` and raises the document to its kind's schema version 2; a Decision the kind's own `governed_by` names is dropped, since a relation that holds for every document of a kind is stated in the kind's `governed_by` and never in the document's header as well (`guideline:finding-context` § Rules, 5; `artifact-types/registry.md` § The Document Header, rule 11), and a citation of it in the text stays. Lint refuses an entry in a standard's `governed_by` that is not a Decision (`STANDARD_GOVERNED_BY_KIND`) and, once the document is at its kind's current schema, a Decision in its `related_records` (`STANDARD_DECISION_FIELD`); both are blocking. `STANDARD_BACKED` is unchanged: a Decision named in any header field or cited in the text backs a standard, so a document not yet migrated keeps passing.
- **The context tool follows a relationship by name**: `trace <subject> --follow <field>` (repeatable) follows only those fields, to their end or to `--depth`, and refuses a field the index does not read as a link.
- The rules are `artifact-types/registry.md` § The Document Header, rule 11, and § Guideline and § Pattern for `governed_by`; `guideline:document-kind-standard` § What Every Kind Meets, 3 and 7; and `guideline:finding-context`.

## Rationale

The perspective that decided this is that a relationship is data, and data has a name that says what it holds (`decision:2026-11-25-document-header-and-identity-fields`). A reference object in a field named for the relationship tells a reader, a check and a query three things a list entry cannot: which document, which kind, and what the document is to it. Once the relationship has a name, lint can refuse an entry of the wrong kind, the context tool can follow just that relationship, and a change to a screen can be traced to every endpoint that serves it by asking `cited-by` and reading the relation name. Stating it on one end keeps one fact in one place.

A generic field fails on two of those three: it makes every entry followable but says nothing of what it is, so a reader still opens each document to learn why it is there, no kind limit applies per relationship, and the context tool can follow only all of them at once.

A template that states every reference field the kind declares is where a writer first meets the kind, so a relationship the template leaves out is one a writer does not know to state; lint keeps the template and the declaration in step, as it already does for required fields.

A new field's name is a verb phrase and the plural of the kind it points to because it then reads, from the holding document, as the sentence it states (an endpoint serves screens) and says in its name which kinds it holds; `governed_by` predates the form and `document-kinds.yaml` already declares it on a registry, a guardrail and a procedure, so it is kept rather than renamed.

Governance is the one relationship every standard states, and `governed_by` already names it on a registry, so a guideline and a pattern take the same field rather than a second name for one relationship. Moving the entries out of `related_records` lets the context tool follow a standard to its Decisions alone. Since `reference_kinds` cannot limit `governed_by` on a standard alone (`FIELD_COLLISION`), a check on standards refuses an entry there that is not a Decision; and once a document is migrated, a Decision left in `related_records` is refused too, because a standard's relationship to a Decision it names in its header is governance, and one its kind already names is cited only in the text. `STANDARD_BACKED` keeps reading every header field, because rule 4 of `decision:2026-12-06-standards-live-in-guidelines-and-decisions-explain-them` asks only that a standard name a Decision, and failing a document before it is migrated would change that rule without adding to the typed relationship, which the migration already writes.

**When to revisit:** when a relationship needs more than a reference object carries (an ordering, a weight, a note per entry); when a kind needs a relationship whose target kinds cannot be listed in advance; or when `field_extensions` is read.

## Options Considered

### A typed header field per relationship, declared on the kind and stated in its template (chosen)

Every relationship is a `reference` or `references` field named for it, limited by `reference_kinds`, and the kind's template states it; `trace --follow` follows a named field.

**Advantages**

- The relationship's meaning travels with it, in the field's name, into lint, the index and every query.
- Lint refuses an entry of a kind the relationship does not allow, which a list cannot express.
- A reader can follow one relationship (`trace --follow serves_screens`) instead of every citation, and see from the other end which documents point at one (`cited-by`, which names the field).
- Builds on what exists: reference fields, `reference_kinds`, the reference checks, the template check and the index's link table; the new code is two checks on standards, one template rule and one option.

**Disadvantages**

- A kind gains a field for each relationship, so its declaration and template grow, and each new relationship needs a declaration change before a document can use it.
- `governed_by` on a guideline or a pattern carries no `reference_kinds`: one field name holds one set across every kind (`FIELD_COLLISION`), and a registry's `governed_by` names guidelines too, so a check on standards alone refuses an entry there that is not a Decision.

### A new field, limited to Decisions, for a standard's governing Decisions

A guideline and a pattern name their governing Decisions in a field of their own, declared with `reference_kinds: [decision]`.

**Advantages**

- Lint refuses an entry that is not a Decision.

**Disadvantages**

- A second name for the relationship `governed_by` already names on a registry, a guardrail and a procedure, which every reader and query then learns twice.
- Every repository's standards move to a field no other kind uses.

### A generic `references` field on every kind

One field, holding reference objects, names every related document.

**Advantages**

- One field to declare, once, for every kind; nothing to name per relationship.
- Every entry resolves and is followable.

**Disadvantages**

- Says nothing of what each entry is to the document: a reader opens every one to learn why it is listed.
- No kind limit per relationship, so an endpoint's screens and its item schemas cannot be checked apart.
- The context tool can follow only all of them at once.

## Consequences

- Kernel tools: lint gains `STANDARD_GOVERNED_BY_KIND` and `STANDARD_DECISION_FIELD`, and `KIND_TEMPLATE` refuses a template that leaves out a reference field its kind declares; `engine-context-retrieval trace` gains `--follow`. An engine, the standards repository and a workspace receive them with their next kernel pin, and a template of theirs that leaves out a reference field is brought into step then.
- A kind that needs a relationship declares a field for it in the same change as the first document that uses it; a design kind such as an endpoint specification declares its relationship fields when it is admitted.
- `field_extensions` is ruled but not yet read, so until it is, a relationship one engine needs on a kernel kind has no field there (`backlog:field-extensions-and-declared-ancestors`).
- The kernel's own guidelines and patterns are migrated in this change. The standards repository's and each engine's are migrated by `engine-migrate` when they move their kernel pin; until then their governing Decisions stay in `related_records` and still pass `STANDARD_BACKED`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
