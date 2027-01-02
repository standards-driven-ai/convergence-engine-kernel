---
backlog_item_uuid: b2f669f7-5659-4dbd-bf6d-b7f913712ded
backlog_item_slug: a-mark-on-written-by-a-harness-wrote
title: "A mark on a written_by value a harness wrote, so an agent's claim reads apart from it"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "With backlog:a-harness-writes-written-by"
concerns: [sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, document_title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# A mark on a written_by value a harness wrote, so an agent's claim reads apart from it

## What

A key on `written_by` saying a harness wrote the value; its absence reads "not attested by a harness".

## Why It Matters

Once a harness writes some values, documents it wrote and documents an agent claimed look alike.

## Context to Resume

Deferred by `decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model`, with `backlog:a-harness-writes-written-by`.

## Intended Shape

One optional key the hook writes and no creator accepts, checked by `WRITTEN_BY`.
