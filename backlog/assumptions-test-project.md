---
backlog_item_uuid: e694ef2f-897d-47ae-b10f-692edd1fc2fd
backlog_item_slug: assumptions-test-project
title: "A test project that allows Assumptions, run before launch"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-27
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "The Assumption kind is built; before launch"
concerns: [decision-records, guardrails]
cites_decisions:
  - {record_kind: decision, record_uuid: f380b5b6-3310-4dea-a305-a71944883c33, record_title: "The kernel's record kinds and their fields"}
---

# A test project that allows Assumptions, run before launch

## What

A test project in which agents may make Assumptions, run end to end to show that recording, citing and computing the standing of Assumptions work well.

## Why It Matters

Assumptions will far outnumber other records. A flaw in how they are recorded or checked would show only at volume, after launch, unless a project exercises them first.

## Context to Resume

Found during: Planning, 2026-11-27.

- A test project that allows assumptions should show whether they work well, and it runs before launch.
- The rulings on Assumptions: `decision:2026-11-26-the-kernel-record-kinds-and-their-fields`.
