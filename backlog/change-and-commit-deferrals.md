---
backlog_item_uuid: 1bb37259-c1cf-4103-aa27-93796b09cea0
backlog_item_slug: change-and-commit-deferrals
title: "The deferred parts of Changes and commits"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Each deferral's own trigger, listed below"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, document_title: "Each commit names its one Change by trailer, chosen by a fixed rule"}
---

# The deferred parts of Changes and commits

## What

Parts of Change and commit support left out when it was built (`guideline:changes-and-commits`), each until its trigger.

## Why It Matters

Each leaves a known gap; listing them keeps a trigger from passing unnoticed.

## Context to Resume

Found during: Building Change trailers, 2026-12-15.

- The rule, the hook, the repair and the checks: `decision:2026-12-15-each-commit-names-its-one-change-by-trailer`; squash and stored paths: `decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on`; the Change's fields and signing: `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-wrote-it`.

## Intended Shape

1. **Each stored path's effect** (added, changed, removed, renamed) beside `changed_paths`. Trigger: a reader of a squash-merged Change needs to know a path was removed or renamed without the history. Gap: only the paths are stored.
2. **Claiming paths before the first commit where squash merging is off.** There a Change claims only documents, so a source file goes with the selected Change. Trigger: sessions routinely commit unclaimed files under the wrong Change. Gap: the selection decides them, and review catches a misplaced file.
3. **Resolving `request_uuid` to a request.** The kernel checks only its form; the steward's lint is to check it names a request. Trigger: the steward reads kernel Changes. Gap: a mistyped request UUID passes the kernel's lint.
4. **The kernel's own `written_by_engine_uuids` warnings** for a non-root holder of an engine-wide key, alongside the other engine-wide keys. Trigger: those warnings are built. Gap: lint says nothing about a broad `written_by_engine_uuids` grant.
