---
backlog_item_uuid: 40ed9b92-cf0c-4b23-b16f-4f2f21dd8495
backlog_item_slug: run-log-schema-version
title: "Run logs carry a document schema version, with a template and a migration step"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first change to the run log's shape that needs a run log to state its version, or that needs committed run logs migrated"
concerns: [guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: 1713ae1b-36f2-4818-a690-679ececbab22, document_title: "A re-run of the review battery after fixes reviews only what the fixes changed"}
---

# Run logs carry a document schema version, with a template and a migration step

## What

The `run_log` kind declares `document_schema_version: 1` in `document-kinds.yaml`, but a run log states no version, the kind has no template, and its one migration step (`run-log-guardrails-phase`) renames a key without stating a version. Give run logs `document_schema_version` (written by `engine-review new-run-log`, as `guideline:shapes-and-migrations` § Changing a Shape 4 sets out for every document), a template stating it (the first for a YAML kind), and a migration step that stamps it.

## Why It Matters

Until this is done, a kernel pinned before a shape change refuses a newer run log by its unknown key, not by its version.

## Context to Resume

Found during: The review battery's re-run over the re-run scoping change (guardrail:versioning-semantics).

- The question came from `guardrail:versioning-semantics` and `guardrail:ruling-conformance` on the battery's re-run over `decision:2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed`.
- Why the kind stayed at version 1 when it gained `reviewed_head` and `reviewed_since`: `decision:2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed` § Consequences.
- What holds meanwhile: `guideline:shapes-and-migrations` § Changing a Shape 1 (a new type or meaning is a new key name), so a run log's shape is told from its keys.

## Intended Shape

`new-run-log` writes `document_schema_version`; `RUN_LOG` checks it as `DOCUMENT_SCHEMA_VERSION` does for other kinds; the kind gains a template and a migration step; logs written before stay readable, as § Changing a Shape 5 requires.
