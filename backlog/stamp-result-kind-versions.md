---
backlog_item_uuid: 2775ed87-b2a6-43cb-95f3-c249c62952d4
backlog_item_slug: stamp-result-kind-versions
title: "Stamp the kind version on every result"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-27
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "The minimal result pin is built"
concerns: [change-control, standards-packages]
cites_backlog_items:
  - {record_kind: backlog_item, record_uuid: c4d9d6eb-850a-4ff7-9365-a50bafc2af6d, record_title: "Semantic versioning for the kernel"}
---

# Stamp the kind version on every result

## What

Every result records the version of the result-kind definition it was made against, so a consumer knows which definition it satisfies.

## Why It Matters

A result kind is an interface between engines. Without the version on the result, a breaking change to the definition cannot be told apart from a result made before it.

## Context to Resume

Found during: Planning, 2026-11-27.

- Stamping versions on result kinds is agreed, and signing is beneficial; both became backlog items. Signing is held by `backlog:release-identity`.
- Breaking changes to shared result-kind packages should include a migration script or plan.
