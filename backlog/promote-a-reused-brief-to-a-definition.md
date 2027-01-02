---
backlog_item_uuid: 657dd001-d1d6-4c00-ad05-58db18968b4c
backlog_item_slug: promote-a-reused-brief-to-a-definition
title: "Promote a brief reused unchanged to an agent definition"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "lint reports a stored brief cited by more than one record (BRIEF_REUSED); or a brief given unchanged in a second request"
concerns: [session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, document_title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# Promote a brief reused unchanged to an agent definition

## What

A brief given unchanged to more than one delegate becomes a candidate agent definition; a member decides whether to promote it.

## Why It Matters

A reused brief is an agent definition nobody versions or reviews.

## Context to Resume

Ruled by `decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model`: lint reports each stored brief cited by more than one document (`BRIEF_REUSED`, a notice). The first candidate is the steward's shared brief for the kernel's review rounds, which today lives outside any repository.

## Intended Shape

A command that writes an agent definition from a stored brief, and the documents citing the brief left as they are.
