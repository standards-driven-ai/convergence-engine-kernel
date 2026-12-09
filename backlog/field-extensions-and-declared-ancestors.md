---
backlog_item_uuid: d89a9553-4017-476c-b866-d9a3f66a183f
backlog_item_slug: field-extensions-and-declared-ancestors
title: "Field extensions and declared ancestors for record kinds"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
discovered_by: "The record-type generalization consideration"
trigger: "A standard module needs a field on a kind another repository or standard module declares"
concerns: [repository-structure]
related_records:
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks"}
---

# Field extensions and declared ancestors for record kinds

## What

A way for a standard module or an engine to add fields to a kind another repository or standard module declares (`field_extensions`), and for a kind to declare an ancestor kind, so that generic tools read a record as its ancestor when they do not know its own kind.

## Why It Matters

Without it a discipline that needs one more field on a shared kind must declare a kind of its own beside the shared one, or do without the field. A contact that references a personal data record, and a goal with fields one engine alone needs, are the known cases.

## Context to Resume

`decision:2026-11-26-record-kinds-are-extended-by-declaration` names `field_extensions` in a declaration, but nothing reads it. A pattern type adds no fields to a pattern, so a question's fields stay prose until a program needs them. Open: whether an extended field is checked where the extension is declared or where the record sits, and how two extensions of one field are refused. A relationship field one engine needs on a kernel kind is a further case: every relationship is a typed field of its own (`decision:2026-12-09-each-relationship-is-a-typed-header-field`), so until extensions are read such a field is declared in the kernel or the relationship waits in `related_records`.

## Intended Shape

A declared extension adds typed fields lint checks on the base kind's records in repositories that select the extending standard module; a declared ancestor lets the context tool and lint fall back to the ancestor's checks.
