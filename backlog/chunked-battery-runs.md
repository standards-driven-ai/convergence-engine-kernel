---
backlog_item_uuid: adc0746f-2a9a-482e-bd87-7c606abec301
backlog_item_slug: chunked-battery-runs
title: "Run the review battery in chunks, such as per use case"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-11-27
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "After launch, when a chunked run is shown to cost no extra tokens or time"
concerns: [guardrails, efficiency]
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Run the review battery in chunks, such as per use case

## What

Run the review battery in parts as work completes (for example once per use case) instead of all together at the end.

## Why It Matters

Findings arrive while the context that produced them is fresh, and a late failure does not send a whole request back.

## Context to Resume

Found during: Planning, 2026-11-27.

- Running the guardrail battery in chunks where possible, rather than all together at the end (for example for specific use cases), is welcome provided it costs no extra tokens or time. This optimization can wait until after launch.
- The battery: `decision:2026-11-27-the-review-battery-is-a-kernel-tool`.
