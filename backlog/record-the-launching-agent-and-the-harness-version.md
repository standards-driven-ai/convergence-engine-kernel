---
backlog_item_uuid: 86aa5fe0-2245-4f49-a10b-ef823bc1cb80
backlog_item_slug: record-the-launching-agent-and-the-harness-version
title: "Record the chain of agents that launched a delegate, and the harness's version"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-28
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A hook input carries the parent agent; or a harness release changes a recorded outcome"
concerns: [sourcing]
cites_decisions:
  - {record_kind: decision, record_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, record_title: "A record names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# Record the chain of agents that launched a delegate, and the harness's version

## What

A delegate's record names the agent that launched it, up to the main session, and the harness's version.

## Why It Matters

Neither is held, so a reader cannot tell which session's delegate made a record, or whether a harness release changed an outcome.

## Context to Resume

Deferred by `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model`: no harness gives a command the parent agent or its own version today.

## Intended Shape

Optional keys on the agent form, written by the harness (`backlog:a-harness-writes-recorded-by`).
