---
backlog_item_uuid: 2adac2cb-a776-46d0-8c66-45e5ea79b578
backlog_item_slug: signing-from-a-phone
title: "A member signs from a phone where a relayed session cannot"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-29
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A member needs to sign, ratify or attest while away from the machine that holds their own terminal"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, document_title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# A member signs from a phone where a relayed session cannot

## What

A way for a member to sign, ratify or attest from a phone in the cases a relayed agent session does not cover. A member's own form of `written_by`, a ratification mark and an attestation are written from the member's own terminal, outside any harness: the document tools refuse `--member-uuid` inside one (`decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model`). Claude Code's Remote Control (`/remote-control`, or `/rc`) lets a phone continue a session running on the member's machine, so whatever is typed there reaches the agent's session and is refused as the member's own act.

## Why It Matters

A member away from their machine can direct work from a phone but cannot sign it, so ratification and Change signing wait until the member is back at a terminal, and a pull request that is otherwise ready stays open.

## Context to Resume

Found during: the request for full Change support (request 01a27cc1), when the maintainer's rulings asked for this as a backlog item.

- Remote Control connects claude.ai/code or the Claude mobile app to a Claude Code session running on the member's machine; the session runs locally, and the phone sends messages into it (Claude Code docs, "Continue local sessions from any device with Remote Control", introduction and § Limitations, https://code.claude.com/docs/en/remote-control, read 2026-12-29). It relays a conversation with the agent; it does not give the phone a terminal outside the harness.
- A signature must stay the member's own act: whatever carries it from the phone must not let an agent write the member form, and must keep the forgery guard (`attested_by_named_member`) meaningful.
- Options not yet weighed: a signing command on the phone that talks to the member's machine outside the agent session; signing on the code host from the phone with a key held there; a short-lived approval the member's terminal later turns into the mark.

## Intended Shape

1. A member can sign a Change, ratify a Decision or attest a fact from a phone, and the mark is indistinguishable in standing from one made at their terminal.
2. No agent session can write that mark on the member's behalf.
3. The cases Remote Control already covers (directing and answering the agent) stay on Remote Control.
