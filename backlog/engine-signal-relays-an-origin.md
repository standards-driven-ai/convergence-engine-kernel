---
backlog_item_uuid: bee12757-60eb-4b60-9bd4-b0d80668ac53
backlog_item_slug: engine-signal-relays-an-origin
title: "engine-signal passes a member's words back with their origin"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "When an engine first needs to pass a member's relayed words back to the steward"
concerns: [session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: 4a93bdc1-b32e-49f8-8509-d42c1bb0679e, document_title: "An engine frames its messages to the steward to a standard, and checks them before sending"}
---

# engine-signal passes a member's words back with their origin

## What

`engine-signal send` takes `--origin-of MESSAGE`, naming a received message whose `origin` the engine passes back, and copies that origin into the new message exactly as received, so the steward reads the member's words as the member's (`pattern:engine-message` § What Does Not Belong).

## Why It Matters

Until then an engine that needs to pass a member's words back can only refer to the received message by its `message_uuid`; the words reach the steward only through that reference.

## Context to Resume

Found during: Building engine-signal.

- The header's `origin` is written by the tools, never by a model (`pattern:engine-message` § The Header). The tool must copy it from a message in this engine's own stream, never take it as an argument.
- The framing check reads the origin's words as the member's, not as the engine's framing, so the closed question may need to say so.

## Intended Shape

`--origin-of` on `send`, refused unless the named message is in this engine's stream and carries an `origin`; tests that the copy is byte for byte and that a hand-written origin is impossible.
