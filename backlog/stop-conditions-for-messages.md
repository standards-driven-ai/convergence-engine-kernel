---
backlog_item_uuid: 02169f49-f7c1-4446-9d97-5fa72cb20e8c
backlog_item_slug: stop-conditions-for-messages
title: "Stop-guard conditions for unread mail, an unarmed wait and unrecorded work"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-06
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "When the stop guard and engine-signal are both in the kernel"
concerns: [session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: 4a93bdc1-b32e-49f8-8509-d42c1bb0679e, document_title: "An engine frames its messages to the steward to a standard, and checks them before sending"}
---

# Stop-guard conditions for unread mail, an unarmed wait and unrecorded work

## What

Three conditions for the kernel's stop guard, each one the session can close:

1. Mail of a kind marked "read before stopping" in `registry:message-kinds` has no acknowledgement.
2. On a harness whose wake is a wait the session arms itself, no wait is running.
3. Work the record lacks: uncommitted changes, unpushed commits, or a message drafted and not sent.

## Why It Matters

A session that stops with an unread `cancel` keeps doing work nobody wants; one that stops without its wait cannot be woken; one that stops with unrecorded work loses it if a successor takes over.

## Context to Resume

Found during: The steward-messaging consideration, 2026-12-06.

- The stop guard is in the kernel (`guideline:stop-guard`); these conditions join it. `engine-signal` is built: unread mail is a message with no acknowledgement in the engine's stream, and a message drafted and not sent is a draft in the engine's git-ignored `.engine-signal/drafts/`.
- A trial on 2026-12-03 delivered one message and a burst of twelve through a stop condition before the session stopped, one continuation each, and released a session whose mail could not be closed.

## Intended Shape

Three condition providers for the stop guard, reading acknowledgements and the wait's state through `engine-signal`, each with a closing action named in its message.
