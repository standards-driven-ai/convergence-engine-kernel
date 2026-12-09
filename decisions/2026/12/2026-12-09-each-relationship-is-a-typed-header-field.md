---
decision_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de
decision_slug: 2026-12-09-each-relationship-is-a-typed-header-field
title: "Each relationship a record states is a typed header field of its own, never a References section"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [vocabulary, documentation, sourcing]
extends:
  - {record_kind: decision, record_uuid: 4d7229b9-2472-443f-993e-95e54033cedc, record_title: "Every record carries its own kind's identity fields"}
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks"}
  - {record_kind: decision, record_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d, record_title: "The context tool answers questions about a record whole, and the review battery uses it"}
  - {record_kind: decision, record_uuid: c20daaaf-f59e-4e03-af0f-afad49ad8acf, record_title: "Standards live in guidelines, and Decisions explain them"}
  - {record_kind: decision, record_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, record_title: "A pattern states a shape to apply, and a guideline guides how to choose"}
related_records:
  - {record_kind: decision, record_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, record_title: "Principles are records defined once, Decisions name the principles that ground them, and tensions are declared between two"}
  - {record_kind: backlog_item, record_uuid: d89a9553-4017-476c-b866-d9a3f66a183f, record_title: "Field extensions and declared ancestors for record kinds"}
related_paths: [src/convergence_engine_kernel/declarations.py, src/convergence_engine_kernel/lint/checks.py, src/convergence_engine_kernel/context_retrieval/relations.py]
---

# Each relationship a record states is a typed header field of its own, never a References section

## Challenge Statement

A document commonly ends in a References section: a list of other documents, by name or by link, that says nothing of how each relates to it. A design record states many relationships of different meanings. An endpoint specification serves screens, realizes acceptance criteria, and reads and writes item schemas; a reader, a reviewer or an agent needs to follow one of those, not all of them at once. A name in a list cannot be followed by a tool, and a link says only that something is related. References sections are to be removed from records everywhere and replaced by typed relationship fields the context tool can follow, never a generic field.

The kernel already reads typed links. A kind declares a `reference` or `references` field holding reference objects (`decision:2026-11-25-record-header-and-identity-fields`), optionally limited by `reference_kinds` (`decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them`); lint checks each entry's kind, UUID, title and section; and `engine-context-retrieval` indexes every such field as a link under the field's name (`decision:2026-12-06-the-context-tool-answers-record-questions-whole`). What was missing was the rule that every relationship takes this form, a check that keeps the section form out, and a way to follow one named relationship rather than every citation: `trace` followed every link out of a record to a depth or within a glob.

A search on 2026-12-09 of the default branches of the kernel (c3365e4), the standards repository (5b447af) and the four engines then built on the kernel (3770c08, b002061, 2132391, cac2af2), for Markdown headings of any level matching References, See also, Related, Further reading, Links or Cross-references, and for the same words in bold, found no record listing related records under such a heading; the one match, a bold **References** in `decision:2026-11-25-record-header-and-identity-fields`, heads that Decision's rules about reference fields. The new check, run from this change against each of those commits, reported nothing.

## Decision

- **Each relationship is a field of its own.** A kind declares one header field for each relationship its records state with other records, named for the relationship as the holding record states it, never a generic name. A new relationship field is named as a verb phrase and the plural of the kind it points to (`serves_screens`, `realizes_acceptance_criteria`, `reads_item_schemas`, `writes_item_schemas`); an existing name such as `governed_by` is kept. It is a `reference` field for one record or `references` for several, holding reference objects `{record_kind, record_uuid, record_title}` with an optional `section`, limited by `reference_kinds` where it may name only some kinds, and checked by the existing reference checks.
- **One end states it.** The record that states the relationship holds the field, and between sealed records the later one (`decision:2026-11-26-later-records-relate-to-earlier-ones`); the other end reads it with `cited-by`, which names the field.
- **The kind's declarer declares the field**, or, once a declaration's `field_extensions` is read (`decision:2026-11-26-record-kinds-are-extended-by-declaration`; `backlog:field-extensions-and-declared-ancestors`), the repository or standard module that needs it.
- **No record lists related records in a section.** A heading below the title naming such a list (References, See also, Related and their variants, as `RELATION_LIST_HEADINGS` in `declarations.py` lists them) is reported (`RELATION_SECTION`, blocking), and a kind that declares such a section is refused (`EXTENSION_DECLARATION`). An entry that states a relationship moves to its field; one that a field, `related_records` or the record's text already names is dropped. A Sources section a kind declares for citing sources outside the records is not such a list.
- **A relationship its kind declares a field for goes in that field**, not in `related_records`, which keeps what it held: the records a record cites without such a field.
- **A guideline or a pattern names its governing Decisions in `governed_by`**, the field a registry, a guardrail and a procedure already use; no new field is added. The kernel migration step `standards-with-governed-by` moves each `related_records` entry of kind decision on a guideline or a pattern into `governed_by` and raises the record to its kind's schema version 2; a Decision the kind's own `governed_by` names is dropped, since a relation that holds for every record of a kind is stated in the kind's `governed_by` and never in the record's header as well (`guideline:finding-context` § Rules, 5; `artifact-types/registry.md` § The Record Header, rule 11), and a citation of it in the text stays. `STANDARD_BACKED` is unchanged: a Decision named in any header field or cited in the text backs a standard, so a record not yet migrated keeps passing.
- **The context tool follows a relationship by name**: `trace <subject> --follow <field>` (repeatable) follows only those fields, to their end or to `--depth`, and refuses a field the index does not read as a link.
- The rules are `artifact-types/registry.md` § The Record Header, rule 11, and § Guideline and § Pattern for `governed_by`; `guideline:record-kind-standard` § What Every Kind Meets, 7; and `guideline:finding-context`.

## Rationale

The perspective that decided this is that a relationship is data, and data has a name that says what it holds (`decision:2026-11-25-record-header-and-identity-fields`). A reference object in a field named for the relationship tells a reader, a check and a query three things a list entry cannot: which record, which kind, and what the record is to it. Once the relationship has a name, lint can refuse an entry of the wrong kind, the context tool can follow just that relationship, and a change to a screen can be traced to every endpoint that serves it by asking `cited-by` and reading the relation name. Stating it on one end keeps one fact in one place.

Each other option fails on one of those three. A generic `references` field makes every entry followable but says nothing of what it is, so a reader still opens each record to learn why it is there, and the context tool can follow only all of them at once. Prose citations in a References section are resolved by lint and indexed by the tool, but as citations in a section, with no relation and no kind limit, and the section drifts from the header that `related_records` already holds.

The check is added before the 2026-12-09 search found a section to remove because the sections are ruled out everywhere, ahead of the standards still to be brought into the engines from other documents; a blocking check stops one being added unnoticed. It is a list of heading names, so it misses a list under a heading it does not know, which review catches, and it would flag a content section legitimately headed with one of those words, for which a waiver is the remedy (`decision:2026-12-08-a-waiver-lets-one-finding-pass`).

A new field's name is a verb phrase and the plural of the kind it points to because it then reads, from the holding record, as the sentence it states (an endpoint serves screens) and says in its name which kinds it holds; `governed_by` predates the form and `record-kinds.yaml` already declares it on a registry, a guardrail and a procedure, so it is kept rather than renamed.

Governance is the one relationship every standard states, and `governed_by` already names it on a registry, so a guideline and a pattern take the same field rather than a second name for one relationship. Moving the entries out of `related_records` lets the context tool follow a standard to its Decisions alone. `STANDARD_BACKED` keeps reading every header field, because rule 4 of `decision:2026-12-06-standards-live-in-guidelines-and-decisions-explain-them` asks only that a standard name a Decision, and failing a record before it is migrated would change that rule without adding to the typed relationship, which the migration already writes.

**When to revisit:** when a relationship needs more than a reference object carries (an ordering, a weight, a note per entry); when a kind needs a relationship whose target kinds cannot be listed in advance; when `field_extensions` is read; or when the heading check flags content sections often enough that waivers become routine.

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
- The heading check works from a list of names.
- `governed_by` on a guideline or a pattern carries no `reference_kinds`: one field name holds one set across every kind (`FIELD_COLLISION`), and a registry's `governed_by` names guidelines too, so lint does not refuse an entry there that is not a Decision.

### A new field, limited to Decisions, for a standard's governing Decisions

A guideline and a pattern name their governing Decisions in a field of their own, declared with `reference_kinds: [decision]`.

**Advantages**

- Lint refuses an entry that is not a Decision.

**Disadvantages**

- A second name for the relationship `governed_by` already names on a registry, a guardrail and a procedure, which every reader and query then learns twice.
- Every repository's standards move to a field no other kind uses.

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
- `field_extensions` is ruled but not yet read, so until it is, a relationship one engine needs on a kernel kind waits in `related_records` (`backlog:field-extensions-and-declared-ancestors`).
- The kernel's own guidelines and patterns are migrated in this change. The standards repository's and each engine's are migrated by `engine-migrate` when they move their kernel pin; until then their governing Decisions stay in `related_records` and still pass `STANDARD_BACKED`.
- Beside the unchecked entry kind noted under the chosen option, a migrated standard that names a Decision governing it alone in `related_records` rather than `governed_by` also passes lint; `guardrail:standards-conformance` catches both in review until a check does (`backlog:standards-governed-by-checks`).
- Work not yet merged that carries a References section moves each entry to a field or drops it before it merges.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
