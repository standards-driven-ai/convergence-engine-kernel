---
backlog_item_uuid: adc0746f-2a9a-482e-bd87-7c606abec301
backlog_item_slug: chunked-battery-runs
title: "Run the review battery in chunks, such as per use case"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-11-27
trigger: "After launch, when a chunked run is shown to cost no extra tokens or time"
concerns: [guardrails, efficiency]
cites_decisions:
  - {record_kind: decision, record_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, record_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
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
