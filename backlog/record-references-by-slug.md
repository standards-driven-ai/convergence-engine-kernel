---
backlog_item_uuid: 6a52ec55-af6e-4420-9906-cbce0d08665f
backlog_item_slug: record-references-by-slug
title: "Whether a record is referenced by UUID and slug as well as title, for every kind at once"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-08
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "on-request"
concerns: [vocabulary]
cites_decisions:
  - {record_kind: decision, record_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, record_title: "Principles are records defined once, Decisions name the principles that ground them, and tensions are declared between two"}
---

# Whether a record is referenced by UUID and slug as well as title, for every kind at once

## What

Decide, for every kind at once, whether a reference object names a record by UUID and slug, as a standard module is named, rather than by UUID and title as today.

## Why It Matters

A slug reads better and changes less than a title, but changing it for principles alone would split one convention in two.

## Context to Resume

Found during: The third standards-organization consideration, on referencing principles.

- `decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` § Decision, point 8.
- A standard module is named by UUID and slug; a record by kind, UUID and title (`artifact-types/registry.md` § The Record Header, 6).

## Intended Shape

A ruling, then a change to the reference object and every record at once.
