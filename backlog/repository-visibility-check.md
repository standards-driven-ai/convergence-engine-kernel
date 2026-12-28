---
backlog_item_uuid: 134d61e2-ed4b-40f6-af6c-440a4a7d8f29
backlog_item_slug: repository-visibility-check
title: "A check that each repository is still private until its release"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "Before the first engine holds content that must not be public"
concerns: [privacy, guardrails]
cites_decisions:
  - {record_kind: decision, record_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, record_title: "Engines are generated from one scaffold that pins the kernel"}
---

# A check that each repository is still private until its release

## What

A check that each engine repository is private on its host until it is released.

## Why It Matters

The repositories hold working records not yet rewritten for release; a repository made public early publishes them.

## Context to Resume

Found during: The kernel's early planning.

It needs a call to the host, which the pre-commit lint does not make, so it was left out of the scaffold.

## Intended Shape

A task that asks the host for each repository's visibility and fails on a public one, run at session start or by the steward.
