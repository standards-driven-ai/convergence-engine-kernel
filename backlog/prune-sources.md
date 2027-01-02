---
backlog_item_uuid: cac541f0-f451-4568-a732-00d0f665daaf
backlog_item_slug: prune-sources
title: "A tool that prunes sources of one form, by date, with an optional move"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-06
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The source records kind exists (backlog:source-documents) and sources of one form pile up past their value"
concerns: [sourcing, efficiency]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, document_title: "Source documents: a form, a source field, a template per form, and research management"}
---

# A tool that prunes sources of one form, by date, with an optional move

## What

A tool that prunes the sources of one form (`source_form`, `backlog:source-documents`) from a repository. An optional filter by date narrows what is pruned: received before a date, after a date, or within a range.

An optional move-to flag moves the matching sources to a given location instead of deleting them, so they can be stored elsewhere or processed later while leaving the repository.

## Why It Matters

Outdated research and other sources that no longer offer value pile up. They cost disk and index time, and they can surface in context long after they stopped being useful. Pruning by form and date removes them in one step; moving them keeps them for later without keeping them in the repository.

## Context to Resume

Found during: Planning, 2026-12-06.

- The idea: a tool that prunes sources of a specific form, with optional parameters by date (before, after or a range) and by subject, and an optional move-to flag that moves them to a specified location instead.
- The filter by subject was dropped on 2027-01-02: a source names no document it bears on (`decision:2027-01-02-a-source-names-no-document-it-bears-on`).
- Depends on the source kind and its forms: `backlog:source-documents`.
- Open: what happens to documents that cite a pruned source. The citation rule (`backlog:cross-repository-citations`) and the fading standing in `backlog:source-documents` bear on it.

## Intended Shape

A program, not an agent task: given a form and an optional date filter, it lists the matching sources, then deletes them or moves them to the given location in one change.
