---
backlog_item_uuid: 13e058c5-a7e8-4e06-a000-f9018ff5a366
backlog_item_slug: principle-queries-in-the-context-tool
title: "Everything that rests on a principle, answered from the context tool's database"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The context tool's database lands beside the standard modules work"
concerns: [efficiency]
cites_decisions:
  - {document_kind: decision, document_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, document_title: "Principles are documents defined once, Decisions name the principles that ground them, and tensions are declared between two"}
---

# Everything that rests on a principle, answered from the context tool's database

## What

Answer "everything that rests on this principle" (standards and Decisions naming it, across the lock) from the context tool's database, as the re-check list when a principle changes or is retired.

## Why It Matters

It is the first of the three uses of principles chosen first; the other two (documents naming none, documents resting on an ended principle) are lint notices already. Measured at 1.3 ms on 20,000 standard modules and 100,000 Decisions.

## Context to Resume

Found during: The third standards-organization consideration, on the uses of principles.

- `decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` § Decision, point 9.
- The context tool is built on its own branch; the query belongs with its database.

## Intended Shape

A query in the context tool, given a lock and a principle, returning every document that names it.
