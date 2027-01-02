---
backlog_item_uuid: d89a9553-4017-476c-b866-d9a3f66a183f
backlog_item_slug: field-extensions-and-declared-ancestors
title: "Field extensions and declared ancestors for document kinds"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A standard module needs a field on a kind another repository or standard module declares"
concerns: [repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, document_title: "Engines and standard modules extend the document kinds by declaration, and one engine-lint loads their checks"}
---

# Field extensions and declared ancestors for document kinds

## What

A way for a standard module or an engine to add fields to a kind another repository or standard module declares (`field_extensions`), and for a kind to declare an ancestor kind, so that generic tools read a document as its ancestor when they do not know its own kind.

## Why It Matters

Without it a discipline that needs one more field on a shared kind must declare a kind of its own beside the shared one, or do without the field. A contact that references a personal data document, and a goal with fields one engine alone needs, are the known cases.

## Context to Resume

Found during: The record-type generalization consideration.

`decision:2026-11-26-document-kinds-are-extended-by-declaration` names `field_extensions` in a declaration, but nothing reads it. A pattern type adds no fields to a pattern, so a question's fields stay prose until a program needs them. Open: whether an extended field is checked where the extension is declared or where the document sits, and how two extensions of one field are refused. A relationship field one engine needs on a kernel kind is a further case: every relationship is a typed field of its own (`decision:2026-12-09-each-relationship-is-a-typed-header-field`), so until extensions are read such a relationship has no field on that kind.

## Intended Shape

A declared extension adds typed fields lint checks on the base kind's documents in repositories that select the extending standard module; a declared ancestor lets the context tool and lint fall back to the ancestor's checks.
