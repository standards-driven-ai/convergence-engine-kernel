---
backlog_item_uuid: 6204effe-199d-4da0-9fe8-b1dc7b1b2107
backlog_item_slug: ci-at-launch
title: "Turn on CI when the kernel is public"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-05
trigger: "Launch, when the kernel repository is public"
concerns: [guardrails, change-control]
cites_decisions:
  - {record_kind: decision, record_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, record_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Turn on CI when the kernel is public

## What

Turn on continuous integration for the kernel and the engines once the kernel is public. Until then CI may fail, and the checks run locally.

## Why It Matters

Until launch only the maintainer's agents commit, and they run every check locally. After launch, outside contributions need CI.

## Context to Resume

Found during: Planning, 2026-12-05.

- CI waits for launch, when the kernel is public, and may fail until then. The checks run locally, and no one else is committing yet.
