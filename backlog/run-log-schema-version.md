---
backlog_item_uuid: 40ed9b92-cf0c-4b23-b16f-4f2f21dd8495
backlog_item_slug: run-log-schema-version
title: "Run logs carry a record schema version, with a template and a migration step"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
discovered_by: "The review battery's re-run over the re-run scoping change (guardrail:versioning-semantics)"
trigger: "The first change to the run log's shape that needs a run log to state its version, or that needs committed run logs migrated"
concerns: [guardrails]
related_records:
  - {record_kind: decision, record_uuid: 1713ae1b-36f2-4818-a690-679ececbab22, record_title: "A re-run of the review battery after fixes reviews only what the fixes changed"}
---

# Run logs carry a record schema version, with a template and a migration step

## What

The `run_log` kind declares `record_schema_version: 1` in `record-kinds.yaml`, but a run log states no version, and the kind has no template and no migration step. Give run logs `record_schema_version` (written by `engine-review new-run-log`), a template stating it, and a migration step, as `guideline:shapes-and-migrations` § Changing a Shape 3 and 4 set out for every kind.

## Why It Matters

Adding the optional `reviewed_head` and `reviewed_since` fields left the kind at version 1: a kind whose records state no version and have nothing to migrate has nothing a raised version would change. The maintainer ruled not to raise it (stated approval of 2026-12-09T13:13:18Z). Until this is done, a kernel pinned before a shape change refuses a newer run log by its unknown key, not by its version.

## Context to Resume

- The question came from `guardrail:versioning-semantics` and `guardrail:ruling-conformance` on the battery's re-run over `decision:2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed`.
- What holds meanwhile: `guideline:shapes-and-migrations` § Changing a Shape 1 (a new type or meaning is a new key name), so a run log's shape is told from its keys.

## Intended Shape

`new-run-log` writes `record_schema_version`; `RUN_LOG` checks it as `RECORD_SCHEMA_VERSION` does for other kinds; the kind gains a template and a migration step; logs written before stay readable, as § Changing a Shape 5 requires.
