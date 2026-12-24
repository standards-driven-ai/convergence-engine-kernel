---
backlog_item_uuid: 164f5f53-e066-4a31-9932-757120b424cc
backlog_item_slug: catalog-lists-patterns
title: "The engine catalog lists an engine's patterns beside its guidelines"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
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
