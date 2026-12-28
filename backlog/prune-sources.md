---
backlog_item_uuid: cac541f0-f451-4568-a732-00d0f665daaf
backlog_item_slug: prune-sources
title: "A tool that prunes sources of one form, by date and subject, with an optional move"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-06
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "The source records kind exists (backlog:source-records) and sources of one form pile up past their value"
concerns: [sourcing, efficiency]
cites_backlog_items:
  - {record_kind: backlog_item, record_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, record_title: "Source records: a form, a source field, a template per form, and research management"}
---

# A tool that prunes sources of one form, by date and subject, with an optional move

## What

A tool that prunes the sources of one form (`source_form`, `backlog:source-records`) from a repository. Optional filters narrow what is pruned:

- by date: received before a date, after a date, or within a range;
- by subject: the records or topics a source is about.

An optional move-to flag moves the matching sources to a given location instead of deleting them, so they can be stored elsewhere or processed later while leaving the repository.

## Why It Matters

Outdated research and other sources that no longer offer value pile up. They cost disk and index time, and they can surface in context long after they stopped being useful. Pruning by form, date and subject removes them in one step; moving them keeps them for later without keeping them in the repository.

## Context to Resume

Found during: Planning, 2026-12-06.

- The idea: a tool that prunes sources of a specific form, with optional parameters by date (before, after or a range) and by subject, and an optional move-to flag that moves them to a specified location instead.
- Depends on the source kind, its forms and its subjects: `backlog:source-records`.
- Open: what happens to records that cite a pruned source. The citation rule (`backlog:cross-repository-citations`) and the fading standing in `backlog:source-records` bear on it.

## Intended Shape

A program, not an agent task: given a form and any filters, it lists the matching sources, then deletes them or moves them to the given location in one change.
