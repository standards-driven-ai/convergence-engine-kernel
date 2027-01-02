---
backlog_item_uuid: a0818489-b55c-40a4-be86-0aaa6850f30c
backlog_item_slug: engine-bounds-return-if-a-need-arises
title: "Engine bounds return if a need arises: the typed bounds not yet compared, and prose only if needed"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "When two engines could own the same record kind or take the same action kind, or routing needs a statement of an engine's bounds that typed facts cannot give"
concerns: [repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, document_title: "Engines cite only the kernel and the standards they select, and state their own boundaries"}
---

# Engine bounds return if a need arises: the typed bounds not yet compared, and prose only if needed

## What

An engine's manifest states the rest of its bounds, and the overlap check compares them: `decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` rules that an engine states its bounds checkably (owned document kinds, result kinds produced, action kinds) and that the overlap check is built over them. Only produced result kinds are declared (`produced_result_kinds`) and compared today. A prose `bounds` field, statements for routing that were never compared, was added on 2026-12-09 and dropped the same day; it returns only on this item's trigger.

## Why It Matters

Two engines that own the same document kind, or take the same action kind, while producing different result kinds, pass the overlap check today.

## Context to Resume

Found during: Dropping the prose bounds field from the engine identity manifest.

- The overlap check: `guideline:finding-what-other-engines-provide` § Overlap; `convergence_engine_kernel.discovery.overlap.result_kind_overlaps`.
- The dropped prose shape: an optional `bounds` list of `{bound_slug, statement}` after `produced_result_kinds`, each statement one line, never compared; checked in `ENGINE_IDENTITY`, read by `discovery.manifest`, written to the catalog and cached in a table of its own. Before adding prose back, check whether a typed fact under the earlier Decision would serve instead, since prose cannot be checked.

## Intended Shape

The manifest's `bounds` field as the earlier Decision names it, stating owned document kinds and action kinds checkably beside `produced_result_kinds`, compared by the same check, with its tests (a different field shape would need a revision of that Decision); prose statements only if routing needs what typed facts cannot give.
