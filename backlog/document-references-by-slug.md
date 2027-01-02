---
backlog_item_uuid: 6a52ec55-af6e-4420-9906-cbce0d08665f
backlog_item_slug: document-references-by-slug
title: "Whether a document is referenced by UUID and slug as well as title, for every kind at once"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "on-request"
concerns: [vocabulary]
cites_decisions:
  - {document_kind: decision, document_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, document_title: "Principles are documents defined once, Decisions name the principles that ground them, and tensions are declared between two"}
---

# Whether a document is referenced by UUID and slug as well as title, for every kind at once

## What

Decide, for every kind at once, whether a reference object names a document by UUID and slug, as a standard module is named, rather than by UUID and title as today.

## Why It Matters

A slug reads better and changes less than a title, but changing it for principles alone would split one convention in two.

## Context to Resume

Found during: The third standards-organization consideration, on referencing principles.

- `decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` § Decision, point 8.
- A standard module is named by UUID and slug; a document by kind, UUID and title (`artifact-types/registry.md` § The Document Header, 6).

## Intended Shape

A ruling, then a change to the reference object and every document at once.
