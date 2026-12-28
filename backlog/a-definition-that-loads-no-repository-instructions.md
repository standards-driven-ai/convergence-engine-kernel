---
backlog_item_uuid: 93eaa837-00dc-435d-a472-2bb9c2d02562
backlog_item_slug: a-definition-that-loads-no-repository-instructions
title: "An agent definition that states it loads no repository instructions"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "The first reader-agent definition written for an engine"
concerns: [session-conduct]
cites_decisions:
  - {record_kind: decision, record_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, record_title: "A record names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# An agent definition that states it loads no repository instructions

## What

An agent definition can state that the agent it defines loads no repository instructions, for a reader that must judge a text blind.

## Why It Matters

Every subagent loads the project's instructions in Claude Code, so a blind reader is built by hand in each session, outside any definition.

## Context to Resume

Raised with `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model`, which makes an identity take its conduct from the repository's instructions; a reader needs the opposite.

## Intended Shape

A field on the `agent_definition` kind and each harness's rendering of it, or a gap where a harness cannot carry it.
