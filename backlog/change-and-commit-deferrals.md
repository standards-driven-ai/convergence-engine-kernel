---
backlog_item_uuid: 1bb37259-c1cf-4103-aa27-93796b09cea0
backlog_item_slug: change-and-commit-deferrals
title: "The deferred parts of Changes and commits"
record_schema_version: 2
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "Building Change trailers, 2026-12-15"
trigger: "Each deferral's own trigger, listed below"
concerns: [change-control]
cites_decisions:
  - {record_kind: decision, record_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, record_title: "Each commit names its one Change by trailer, chosen by a fixed rule"}
---

# The deferred parts of Changes and commits

## What

Parts of Change and commit support left out when it was built (`guideline:changes-and-commits`), each until its trigger.

## Why It Matters

Each leaves a known gap; listing them keeps a trigger from passing unnoticed.

## Context to Resume

- The rule, the hook, the repair and the checks: `decision:2026-12-15-each-commit-names-its-one-change-by-trailer`; squash and stored paths: `decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on`; the Change's fields and signing: `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-recorded-it`.

## Intended Shape

1. **Keeping a commit's signature through the repair.** `add-missing-change-trailers` makes commits again without their GPG or SSH signatures. Trigger: a repository requires signed commits. Gap until then: a repaired commit is unsigned, and the repair says nothing about it.
2. **Each stored path's effect** (added, changed, removed, renamed) beside `changed_paths`. Trigger: a reader of a squash-merged Change needs to know a path was removed or renamed without the history. Gap: only the paths are stored.
3. **Claiming paths before the first commit where squash merging is off.** There a Change claims only records, so a source file goes with the selected Change. Trigger: sessions routinely commit unclaimed files under the wrong Change. Gap: the selection decides them, and review catches a misplaced file.
4. **Resolving `request_uuid` to a request.** The kernel checks only its form; the steward's lint is to check it names a request. Trigger: the steward reads kernel Changes. Gap: a mistyped request UUID passes the kernel's lint.
5. **A pre-push hook running `engine-lint commits`.** Today it runs in CI and by `task lint-commits`. Trigger: a push lands commits CI then rejects more than occasionally. Gap: the range checks run after the push.
6. **The kernel's own `recorded_by_engine_uuids` warnings** for a non-root holder of an engine-wide key, alongside the other engine-wide keys. Trigger: those warnings are built. Gap: lint says nothing about a broad `recorded_by_engine_uuids` grant.
