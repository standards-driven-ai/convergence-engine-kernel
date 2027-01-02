---
registry_uuid: d72cd0b8-476a-4c99-9c5f-0a11d27ce85c
registry_slug: message-kinds
title: "Message Kinds"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 4a93bdc1-b32e-49f8-8509-d42c1bb0679e, document_title: "An engine frames its messages to the steward to a standard, and checks them before sending"}
  - {document_kind: guideline, document_uuid: 59c08b9a-2dde-4691-9640-8fae2ef86ca3, document_title: "Messages between an engine and its steward"}
---

# Message Kinds

The kinds of message an engine and its steward exchange, each with who sends it, when it wakes the receiver, and whether the receiver must read it before it stops. The message header carries one of these in `kind`; how each kind is framed is `guideline:engine-messages` (why: `decision:2026-12-06-an-engine-frames-its-messages-and-checks-them-before-sending`).

A wake is `at-once` (the receiver is woken as soon as the message arrives), `soon` (several messages arriving close together share one wake) or `none` (read at the receiver's next turn). A kind read before stopping is an obligation the receiver closes, by acting on the message or deferring it with a reason, before its session may stop.

| Value | Sent by | Wake | Read before stopping | Meaning |
| --- | --- | --- | --- | --- |
| `need` | engine | soon | no | A result another discipline must produce before this engine can finish an ask |
| `question` | engine, steward | at-once | yes | A question for the receiver. From an engine: something only a member or the steward can answer. From the steward: what an engine's message falls short on, or anything else only the engine can answer |
| `ready` | engine | soon | no | Work on an ask is ready to integrate |
| `blocked` | engine | at-once | no | Work on an ask cannot continue, and what would unblock it |
| `attention` | engine | at-once | no | The session waits on a prompt only a person at its terminal can answer |
| `ended` | engine | soon | no | The engine's session for the request has ended, and how |
| `ask` | steward | at-once | no | An ask routed to this engine |
| `amendment` | steward | at-once | yes | A change to what an ask wants |
| `answer` | steward | at-once | yes | The reply to an engine's `question` or `need` |
| `cancel` | steward | at-once | yes | Stop work on an ask |
| `status-request` | steward | soon | no | Say where an ask stands |
