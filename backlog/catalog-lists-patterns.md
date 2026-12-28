---
backlog_item_uuid: 164f5f53-e066-4a31-9932-757120b424cc
backlog_item_slug: catalog-lists-patterns
title: "The engine catalog lists an engine's patterns beside its guidelines"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "When an engine first publishes a pattern another engine could reuse"
concerns: [standards-packages]
cites_decisions:
  - {record_kind: decision, record_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, record_title: "A pattern states a shape to apply, and a guideline guides how to choose"}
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
