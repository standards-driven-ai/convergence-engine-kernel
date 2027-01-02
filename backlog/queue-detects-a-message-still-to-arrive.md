---
backlog_item_uuid: 5a3a0977-0d88-47f7-8126-b851099fafd3
backlog_item_slug: queue-detects-a-message-still-to-arrive
title: "The message queue tells a receiver that a message has not arrived yet"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "When a receiver needs to know that a message in its stream has not arrived yet"
concerns: [repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: b77250e1-c145-459d-893b-31612bd6e675, document_title: "Each message-queue file is named by a UUID minted for it and written once, so merges never conflict"}
---

# The message queue tells a receiver that a message has not arrived yet

## What

A receiver reading a stream of the message queue can tell that a message its sender wrote has not arrived yet, and holds the messages after it until it does, as the inbox did when a stream was counted.

## Why It Matters

Since each queue file is named by its own UUID (`decision:2026-12-09-queue-files-are-named-by-their-own-uuid-so-merges-never-conflict`), nothing counts a stream: a message that arrives by a later merge is listed in its place among the unread, and a receiver may act on a later message first without knowing an earlier one is still to come.

## Context to Resume

Found during: Naming queue files by their own UUID, which dropped the stream's count.

- The count was dropped because two hosts writing one stream could write the same sequence, and the merge would conflict (`decision:2026-12-09-queue-files-are-named-by-their-own-uuid-so-merges-never-conflict`); whatever replaces it must still never write a path another write could choose (`guideline:engine-messages` § Where Messages Are Kept).
- An option already named: each message names the `message_uuid` of the message before it in its stream, so a message whose predecessor is absent marks a gap. Open question: two hosts writing one stream each name the same predecessor, so the chain forks; the receiver must accept a fork and still find a missing link.
- An engine already refuses a message whose holder epoch is older than the newest it has seen for the request (`pattern:engine-message` § The Header, `holder_epoch`), which narrows when two writers share a stream.

## Intended Shape

A header field naming the previous message, written by the tools; the inbox reports the first message whose predecessor is missing and holds the ones after it; tests with two writers merged in either order, and with a predecessor that arrives late.
