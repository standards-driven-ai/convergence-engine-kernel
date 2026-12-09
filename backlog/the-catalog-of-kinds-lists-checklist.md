---
backlog_item_uuid: e1c0856a-946a-47f6-97b6-6dd0bdfa9e86
backlog_item_slug: the-catalog-of-kinds-lists-checklist
title: "The standards repository's catalog of kinds lists the checklist kind"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-09
discovered_by: "The review battery's re-run over the record-kind boundaries"
trigger: "The standards repository holds a catalog of kinds, or the ratifier rules on the deferred entry"
concerns: [repository-structure]
related_records:
  - {record_kind: decision, record_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97, record_title: "A record's kind is chosen by a stated test, and a checklist is a kind of its own"}
---

# The standards repository's catalog of kinds lists the checklist kind

## What

`guideline:record-kind-standard` § Adding a Kind, 6 asks for a catalog entry in the standards repository's catalog of kinds in the same round a kind is admitted. `decision:2026-12-09-record-kinds-are-chosen-by-a-stated-test` admits `checklist`, but the standards repository's `registries/` (read 2026-12-09) held only `domains.md`, `stacks.md` and the index, with no catalog of kinds to add the entry to.

## Why It Matters

Until the entry exists, a session proposing a new kind cannot find `checklist` in the catalog when it checks for overlap (§ When a New Kind Is Warranted, 3).

## Context to Resume

- Whether the entry may wait for the catalog is put to the ratifier on the pull request that admits the kind.
- The entry belongs to the standards repository, whose session writes it; this item keeps the kernel's side until it lands.

## Intended Shape

The catalog lists `checklist` with its purpose sentence (`record-kinds.yaml`) and the kernel as declarer. This item is removed when that entry merges.
