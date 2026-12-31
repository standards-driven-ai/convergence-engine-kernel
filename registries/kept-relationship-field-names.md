---
registry_uuid: 2b43eab0-b744-4c5e-a88b-e4f7603c0a9b
registry_slug: kept-relationship-field-names
title: "Kept Relationship Field Names"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: b650260b-f840-42f7-b564-26a30f73d99c, document_title: "A document cites another in a field named for the cited kind, and no field holds a relationship generically"}
---

# Kept Relationship Field Names

The relationship fields declared before the naming form (`pattern:relationship-field-names`), and those a ruling names where no one kind can be, kept on any kind and never renamed; `RELATIONSHIP_FIELD_NAME` accepts each without the form. Each meaning is a summary; the kind that declares the field defines it (`document-kinds.yaml`, `artifact-types/registry.md`). Why: `decision:2026-12-15-a-document-cites-another-in-a-field-named-for-its-kind`.

| Value | Meaning |
| --- | --- |
| `carries_forward` | Keeps a reviser or extender of a superseded document in force, now against this document |
| `cited_sources` | The documents a fact is concluded from |
| `conforms_to` | The standards a document applied, at their versions; any kind, since standard modules declare their own (a Decision only where no standard carries the rule) |
| `discovered_by_document` | The document whose work found this one |
| `earlier_pass` | The earlier pass this one follows |
| `enforces` | The standards a guardrail checks |
| `extends` | Documents this one adds to without changing |
| `gap_in` | Where an Assumption's gap is: the document, or the nearest document that would hold it, at a section or part where one applies; any kind, since standard modules declare their own |
| `governed_by` | What governs this document |
| `objects_to` | The document an objection disputes |
| `permitted_by` | The Decision or setting that lets an assumption stand until its owner accepts it |
| `principles` | The principles a document rests on |
| `principles_set_aside` | The principles a document sets aside |
| `prior_work` | Earlier work this document builds on |
| `retires` | Documents this one ends |
| `revises` | Documents whose named part this one replaces |
| `supersedes` | Documents this one replaces whole |
