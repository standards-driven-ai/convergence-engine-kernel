---
backlog_item_uuid: a0818489-b55c-40a4-be86-0aaa6850f30c
backlog_item_slug: engine-bounds-return-if-a-need-arises
title: "Engine bounds return if a need arises"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-09
discovered_by: "Dropping the prose bounds field from the engine identity manifest"
trigger: "When routing, the overlap check or an engine's scope needs a statement of an engine's bounds that the typed facts it already declares cannot give"
concerns: [repository-structure]
related_records:
  - {record_kind: decision, record_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, record_title: "Engines cite only the kernel and the standards they select, and state their own boundaries"}
---

# Engine bounds return if a need arises

## What

The engine identity manifest states an engine's bounds again, should a need arise that the typed facts an engine already declares cannot meet.

## Why It Matters

Nothing today: an engine's bounds are the typed facts `decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` defines (the record kinds it owns, the result kinds it produces, its action kinds), and the overlap check compares produced result kinds. A prose `bounds` field was added and dropped on 2026-12-09, on the maintainer's ruling that it returns only if needed.

## Context to Resume

- The dropped shape: an optional `bounds` list of `{bound_slug, statement}` after `produced_result_kinds`, each statement one line of prose for routing, never compared; checked in `ENGINE_IDENTITY`, read by `discovery.manifest`, written to the catalog and cached in a table of its own.
- Before adding it back, check whether a new typed fact under the earlier Decision would serve instead, since prose cannot be checked.

## Intended Shape

A revision of `decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` naming the need, then the field, its lint, the catalog and cache readers, and their tests.
