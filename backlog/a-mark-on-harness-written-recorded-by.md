---
backlog_item_uuid: b2f669f7-5659-4dbd-bf6d-b7f913712ded
backlog_item_slug: a-mark-on-harness-written-recorded-by
title: "A mark on a recorded_by value a harness wrote, so an agent's claim reads apart from it"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "With backlog:a-harness-writes-recorded-by"
concerns: [sourcing]
cites_decisions:
  - {record_kind: decision, record_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, record_title: "A record names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# A mark on a recorded_by value a harness wrote, so an agent's claim reads apart from it

## What

A key on `recorded_by` saying a harness wrote the value; its absence reads "not attested by a harness".

## Why It Matters

Once a harness writes some values, records it wrote and records an agent claimed look alike.

## Context to Resume

Deferred by `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model`, with `backlog:a-harness-writes-recorded-by`.

## Intended Shape

One optional key the hook writes and no creator accepts, checked by `RECORDED_BY`.
