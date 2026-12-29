---
backlog_item_uuid: 16d8f652-7fb7-4d75-bd27-15a5baa3437f
backlog_item_slug: official-repository-briefs-kept-in-the-members-workspace
title: "Keep the briefs of official-repository work in the member's own workspace"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A group asks to record the briefs of delegates working in an official repository"
concerns: [sourcing, privacy]
cites_decisions:
  - {record_kind: decision, record_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, record_title: "A record names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# Keep the briefs of official-repository work in the member's own workspace

## What

A delegate working in an official repository has its brief kept in the member's own workspace, where the member's records already live, rather than in the official repository or nowhere.

## Why It Matters

An official repository records no brief (`advanced.recording.delegate_brief` is off there), so the instructions half of what made a delegate's record is lost for official-repository work. A workspace may hold its own content, so a brief kept there loses nothing the official repository may not hold.

## Context to Resume

Deferred by `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model`, which keeps briefs off in official repositories.

**Constraint:** no official repository ever reads, names or points to a workspace. The official record keeps no reference to where its brief is kept; any link runs from the workspace to the official record, never back.

## Intended Shape

The workspace stores each brief once by digest, as `briefs/{sha256}.yaml` does today, together with the official repository and the record it was given for; nothing in the official repository changes.
