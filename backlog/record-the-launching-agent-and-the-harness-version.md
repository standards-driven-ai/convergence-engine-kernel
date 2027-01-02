---
backlog_item_uuid: 86aa5fe0-2245-4f49-a10b-ef823bc1cb80
backlog_item_slug: record-the-launching-agent-and-the-harness-version
title: "Record the chain of agents that launched a delegate, and the harness's version"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A hook input carries the parent agent; or a harness release changes a recorded outcome"
concerns: [sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, document_title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# Record the chain of agents that launched a delegate, and the harness's version

## What

A document a delegate wrote names the agent that launched it, up to the main session, and the harness's version.

## Why It Matters

Neither is held, so a reader cannot tell which session's delegate made a document, or whether a harness release changed an outcome.

## Context to Resume

Deferred by `decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model`: whether any harness gives a command the parent agent or the harness's own version, and which of its pages say so, is part of the work; `guideline:harness-support` § What Made a Document names what harnesses give a command (their marker and, in Claude Code, the effort), and neither the parent agent nor the harness's version.

## Intended Shape

Optional keys on the agent form, written by the harness (`backlog:a-harness-writes-written-by`).
