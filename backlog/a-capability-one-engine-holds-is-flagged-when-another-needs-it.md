---
backlog_item_uuid: bc9d352f-7ddd-40da-92da-75d715c45db9
backlog_item_slug: a-capability-one-engine-holds-is-flagged-when-another-needs-it
title: "A capability one engine holds is flagged when another engine needs it"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-29
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A second engine needs a capability that one engine already holds, or a session starts building one"
concerns: [repository-structure, efficiency]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: ace97afa-f45d-4e4f-8c89-4727904e8ff4, document_title: "Engines state their bounds in the manifest, and a check catches two engines that overlap"}
---

# A capability one engine holds is flagged when another engine needs it

## What

When one engine builds a capability inside itself (for example, a blind import of source material, checked by a reader who has not seen the source), and another engine later needs the same capability, the need is flagged so the capability is moved to where both can reuse it (the kernel or a shared standard module) rather than built a second time.

## Why It Matters

Two engines that each build the same capability drift apart, double the maintenance, and give the same kind of work two different results, which is the variance engines exist to remove.

## Context to Resume

Found during: the request for full Change support (request 01a27cc1), when the maintainer's rulings asked for this as a backlog item.

- Related: engines state their bounds and a check catches two engines that overlap (`backlog:engine-bounds-and-overlap-check`, cited); overlap of bounds is about what engines are for, this backlog item is about what they have built.
- Open: where an engine declares the capabilities it holds (its manifest is the likely home), how a session learns another engine already holds one before building it, and who decides where a shared capability moves.

## Intended Shape

1. Each engine declares the reusable capabilities it holds.
2. A session about to build a capability, or an engine declaring one, is told when another engine already holds it.
3. A capability two engines need moves to the kernel or a standard module, and both engines use it from there.
