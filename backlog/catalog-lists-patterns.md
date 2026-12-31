---
backlog_item_uuid: 164f5f53-e066-4a31-9932-757120b424cc
backlog_item_slug: catalog-lists-patterns
title: "The engine catalog lists an engine's patterns beside its guidelines"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "When an engine first publishes a pattern another engine could reuse"
concerns: [standard-modules]
cites_decisions:
  - {document_kind: decision, document_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, document_title: "A pattern states a shape to apply, and a guideline guides how to choose"}
---

# The engine catalog lists an engine's patterns beside its guidelines

## What

`engine-catalog generate` reads an engine's identity, its guidelines and its installed commands, and lists each guideline as a standard the engine provides. Patterns (`patterns/{pattern_type}/{slug}.md`) are standards too, and are not read.

## Why It Matters

A session about to write a shape another engine already states (a message schema, an event-naming format) finds nothing in the catalog and writes a second copy.

## Context to Resume

Found during: Adding the pattern kind to the kernel.

- `src/convergence_engine_kernel/discovery/sources.py` reads only `guidelines/`; the catalog's entries name a standard as `guideline:{slug}`.
- Why patterns exist: `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice`.

## Intended Shape

The catalog reads `patterns/` beside `guidelines/`, lists each pattern as `pattern:{slug}` with its type, and `engine-catalog find` matches a type as well as a title.
