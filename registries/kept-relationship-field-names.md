---
registry_uuid: 2b43eab0-b744-4c5e-a88b-e4f7603c0a9b
registry_slug: kept-relationship-field-names
title: "Kept Relationship Field Names"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: b650260b-f840-42f7-b564-26a30f73d99c, record_title: "A record cites another in a field named for the cited kind, and no field holds a relationship generically"}
---

# Kept Relationship Field Names

The relationship fields declared before the naming form (`pattern:relationship-field-names`), and those a ruling names where no one kind can be, kept on any kind and never renamed; `RELATIONSHIP_FIELD_NAME` accepts each without the form. Each meaning is a summary; the kind that declares the field defines it (`record-kinds.yaml`, `artifact-types/registry.md`). Why: `decision:2026-12-15-a-record-cites-another-in-a-field-named-for-its-kind`.

| Value | Meaning |
| --- | --- |
| `carries_forward` | Keeps a reviser or extender of a superseded record in force, now against this record |
| `cited_sources` | The records a fact is concluded from |
| `conforms_to` | The standards a record applied, at their versions; any kind, since standard modules declare their own (a Decision only where no standard carries the rule) |
| `discovered_by_record` | The record whose work found this one |
| `earlier_pass` | The earlier pass this one follows |
| `enforces` | The standards a guardrail checks |
| `extends` | Records this one adds to without changing |
| `gap_in` | Where an Assumption's gap is: the record, or the nearest record that would hold it, at a section or part where one applies; any kind, since standard modules declare their own |
| `governed_by` | What governs this record |
| `objects_to` | The record an objection disputes |
| `permitted_by` | The Decision or setting that lets an assumption stand until its owner accepts it |
| `principles` | The principles a record rests on |
| `principles_set_aside` | The principles a record sets aside |
| `prior_work` | Earlier work this record builds on |
| `retires` | Records this one ends |
| `revises` | Records whose named part this one replaces |
| `supersedes` | Records this one replaces whole |
