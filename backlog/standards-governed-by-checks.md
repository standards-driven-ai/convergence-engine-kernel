---
backlog_item_uuid: 43dc8007-5163-42d1-9516-c4a596270526
backlog_item_slug: standards-governed-by-checks
title: "Checks on what a standard's governed_by holds"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
discovered_by: "Review battery, 2026-12-09"
trigger: "A guideline or pattern is found in review with a governed_by entry that is not a Decision, or with a Decision governing it alone left in related_records"
concerns: [vocabulary]
related_records:
  - {record_kind: decision, record_uuid: 9cd67ee4-b9e5-4616-8160-1bb713aa11de, record_title: "Each relationship a record states is a typed header field of its own, never a References section"}
---

# Checks on what a standard's governed_by holds

## What

Two things about a guideline's or a pattern's `governed_by` that lint does not check:

- An entry there that is not a Decision passes. The field carries no `reference_kinds`, because one field name holds one set across every kind (`FIELD_COLLISION`) and a registry's `governed_by` names guidelines too.
- A migrated standard (record schema version 2) that names a Decision governing it alone in `related_records`, not in `governed_by`, passes `STANDARD_BACKED`, which accepts a Decision in any header field.

Until a check covers them, `guardrail:standards-conformance` catches them in review: a header follows its kind's section in `artifact-types/registry.md` (§ Guideline, § Pattern).

## Why It Matters

`trace --follow governed_by` reaches a standard's governing Decisions only when they are in that field. An entry of another kind there, or a governing Decision left in `related_records`, makes the answer wrong without anything reporting it.

## Context to Resume

- The relationship field and the step that moves a standard's Decisions into it: `decision:2026-12-09-each-relationship-is-a-typed-header-field`.
- The first gap could be closed by letting a kind narrow a shared field's `reference_kinds`, or by a check on standards alone. The second cannot be checked from the header, since a Decision in `related_records` may be one the record only cites; telling the two apart is a reader's judgement.

## Intended Shape

A lint check, named for what it reports, that refuses an entry in a guideline's or a pattern's `governed_by` whose `record_kind` is not decision. The second gap stays with review unless a reliable signal is found.
