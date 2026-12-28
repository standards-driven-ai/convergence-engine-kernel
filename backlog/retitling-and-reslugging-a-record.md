---
backlog_item_uuid: c1ab2c42-70bb-4397-8a40-7a6bcc63a332
backlog_item_slug: retitling-and-reslugging-a-record
title: "The record tools retitle and reslug a record"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5}
trigger: "An agent or member retitles or reslugs a record by hand again, or a reference breaks because a title or slug changed"
concerns: [repository-structure]
cites_backlog_items:
  - {record_kind: backlog_item, record_uuid: 6a52ec55-af6e-4420-9906-cbce0d08665f, record_title: "Whether a record is referenced by UUID and slug as well as title, for every kind at once"}
cites_registries:
  - {record_kind: registry, record_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, record_title: "Record Kinds and the Record Header"}
---

# The record tools retitle and reslug a record

## What

`engine-record` creates records but cannot retitle or reslug one. Changing a record's title or slug is done by hand: its header, its H1, its file name for a kind whose home holds the slug, and every reference object elsewhere that copies its `record_title`.

## Why It Matters

A hand retitle can leave the H1, the file name or other records' copied titles out of step, which lint then reports one by one; and the edit is the kind of hand-written field work the tools exist to remove. An agent had to retitle a backlog item by hand during this pull request's work.

## Context to Resume

- The creators live in `src/convergence_engine_kernel/records/` (`create.py`, `cli.py`); lint already checks a reference object's `record_title` against the record it names.
- `backlog:record-references-by-slug` asks whether references carry a slug as well as a title, which would widen what a reslug must rewrite.
- A slug is part of a record's identity in its home path for dated kinds; whether a reslug is allowed at all for a sealed record is a question for the record-kind rules.

## Intended Shape

`engine-record retitle UUID --title …` and `engine-record reslug UUID --slug …`: rewrite the header and the H1, move the file where its home holds the slug, and rewrite every reference object in the repository that copies the old title, under the current Change; refused for a record whose kind forbids it.
