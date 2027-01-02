---
backlog_item_uuid: 6204effe-199d-4da0-9fe8-b1dc7b1b2107
backlog_item_slug: ci-at-launch
title: "Turn on CI when the kernel is public"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-05
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Launch, when the kernel repository is public"
concerns: [guardrails, change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Turn on CI when the kernel is public

## What

Turn on continuous integration for the kernel and the engines once the kernel is public. Until then CI may fail, and the checks run locally.

## Why It Matters

Until launch only the maintainer's agents commit, and they run every check locally. After launch, outside contributions need CI.

## Context to Resume

Found during: Planning, 2026-12-05.

- CI waits for launch, when the kernel is public, and may fail until then. The checks run locally, and no one else is committing yet.
