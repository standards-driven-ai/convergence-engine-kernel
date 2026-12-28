---
backlog_item_uuid: 657dd001-d1d6-4c00-ad05-58db18968b4c
backlog_item_slug: promote-a-reused-brief-to-a-definition
title: "Promote a brief reused unchanged to an agent definition"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-28
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "lint reports a stored brief cited by more than one record (BRIEF_REUSED); or a brief given unchanged in a second request"
concerns: [session-conduct]
cites_decisions:
  - {record_kind: decision, record_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, record_title: "A record names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# Promote a brief reused unchanged to an agent definition

## What

A brief given unchanged to more than one delegate becomes a candidate agent definition; a member decides whether to promote it.

## Why It Matters

A reused brief is an agent definition nobody versions or reviews.

## Context to Resume

Ruled by `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model`: lint reports each stored brief cited by more than one record (`BRIEF_REUSED`, a notice). The first candidate is the steward's shared brief for the kernel's review rounds, which today lives outside any repository.

## Intended Shape

A command that writes an agent definition from a stored brief, and the records citing the brief left as they are.
