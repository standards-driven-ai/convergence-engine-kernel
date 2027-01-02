---
decision_uuid: 4a93bdc1-b32e-49f8-8509-d42c1bb0679e
decision_slug: 2026-12-06-an-engine-frames-its-messages-and-checks-them-before-sending
title: "An engine frames its messages to the steward to a standard, and checks them before sending"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-06
concerns: [session-conduct, efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# An engine frames its messages to the steward to a standard, and checks them before sending

## Challenge Statement

An engine that needs another discipline's result, has a question, or has finished work tells its steward in a message, and the steward routes what the message asks for. A member's request is restated by the steward before it is routed, because a request from outside can carry more weight than the standards and pull an engine away from them, which obstructs convergence. The first proposal treated an engine's messages the same way: the steward would restate each `need`, and a closed question would check the restatement. That puts the check after the message has left the engine, with the party that did not write it.

## Decision

- An engine's messages to its steward follow one kernel standard, `guideline:engine-messages`: the header, the kinds (`registry:message-kinds`), the fixed fields of each kind, and what a message may and may not hold.
- Before sending, the engine checks its message with that standard's closed question and, when the check fails, revises the message and checks it again.
- The steward does not restate an engine's message. It routes a `need` as the engine framed it.
- Words a member gave, relayed by the steward word for word with their origin written by the tools, are received by an engine as that member's own statement.

## Rationale

Restatement exists to protect the standards from outside requests; an engine's messages are not outside. They come from inside the system, written by a session that already works to the standards, so the reason a member's request is restated does not apply to them. What an engine's messages need instead is a clear standard for how to frame them and what belongs in them, and a check that each message meets it.

Where the check runs decides how cheaply an error is fixed. The engine knows what it meant, so it is the party best placed to correct a message, and correcting it before sending costs one quick check: under a second on a fast closed-question service or a trained adapter, somewhat longer on a general model, and at low cost either way. A restatement found wrong at the steward has no clear repair: the message could go back to the engine, or the steward could restate it again, and nobody would be sure whose wording to fix. The feedback cycle is longer, recovery is harder and costs more, and the process gains more places to go wrong. A fixed set of fields makes the check decidable: each field is present and fits its purpose, or it is not. Fixed fields alone are not enough, since a field can be present and still say nothing useful.

Relayed words kept exactly as received, beside the steward's framing, are the member's and not a paraphrase, so an engine treats them as it would the member speaking to it, whichever member gave them.

**When to revisit:** if checked messages are still often misrouted or asked about by the steward; if the closed question cannot run in about a second on the model the engine uses.

## Options Considered

### The engine frames to a standard and checks before sending (chosen)

**Advantages**

- The party that knows the intent corrects the message, at once, before anything has left it.
- The check is quick and cheap: under a second on a fast closed-question model.
- The steward reads a message whose shape it can rely on, and routes it without another exchange.
- The standard, the kinds and the check live in the kernel, so every engine frames and checks alike.

**Disadvantages**

- Every engine runs a check before each message, which costs time on a slow model.

### The steward restates each engine message, checked by a closed question

**Advantages**

- Every routed need is in the steward's words.

**Disadvantages**

- A wrong restatement is found after the engine has sent; repairing it takes another exchange, and it is unclear whether the engine or the steward should repair it.
- The check is applied to the steward's words, not to what the engine meant.
- The longer feedback cycle makes recovery slower and more costly, for a protection meant for outside requests that engine messages do not need.

### Fixed fields, no check

**Advantages**

- Nothing to run before sending.

**Disadvantages**

- A field can be present and still not say what it should, as when an example of done is vague; nothing catches it before the steward routes.

## Consequences

- The kernel holds the standard, the kinds and the closed question, so every engine frames and checks the same way.
- `engine-signal` refuses to send a message whose fixed fields are missing, writes the header itself, and runs the check before it sends: on the closed-question service where the disclosure gates allow, otherwise through a review agent in the engine's own session, whose answer the session records with the tool. It reads the kinds and their fixed fields from the registry and the guideline, so the standard and the tool cannot drift apart.
- The steward's routing reads a `need`'s fields directly; its own restatement applies only to what members ask.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
