---
decision_uuid: 4f4c563e-3406-403c-bd45-4d76a1a2731d
decision_slug: 2026-11-27-every-engine-acts-on-confirmed-intent
title: "Every engine acts on confirmed intent, which may be settled before the engine is called"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-27
concerns: [session-conduct]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [c41d0a5185a98b2d13959ea9ca56ba69c1233d00]}
cites_decisions:
  - {document_kind: decision, document_uuid: 063c559d-026d-4e13-9cac-4caaadcb911a, document_title: "Discipline, standard module and engine"}
---

# Every engine acts on confirmed intent, which may be settled before the engine is called

## Challenge Statement

Acting on a member's confirmed intent was one engine's rule, and whether it belongs to Product alone was open; an answer held only in Product's backlog would reach no other engine. Engines also run in chains, where one engine's result is the next engine's input; a rule that each engine confirms intent for itself would have every engine in a chain ask the member the same question.

## Decision

- Every engine acts on the member's confirmed intent, not only the engine that first held the rule.
- In a chain, the intent may already be settled before an engine is called; the engine then acts on the intent it receives rather than confirming it again.
- Before a result passes to another engine or is committed, it is fully settled and every applicable check has run.

How each rule is applied: `guideline:session-conduct` § Acting on Intent.

## Rationale

Acting on intent is foundational to convergence engines, not a practice of one discipline. An engine that acts on an unconfirmed reading of a request can produce the wrong result correctly, and every check it passes only confirms the wrong thing; this holds whichever engine is acting. So the rule belongs to every engine.

The chain changes where the intent is confirmed, not whether it is. When an engine is called partway through a chain, the intent has often been settled upstream, together with the request it belongs to; confirming it again would ask the member what they already answered. The engine instead acts on the intent it receives, which is why intent must travel with the request in a common form.

Passing intent down a chain is safe only if what passes with it is sound. A result that moves to another engine, or is committed, is therefore fully settled and has passed every applicable check first; the full battery runs on everything it applies to. A downstream engine then builds on a checked result rather than inheriting an unsettled one.

**When to revisit:** if intent passed down a chain is found to drift from what the member confirmed.

## Options Considered

### A rule for every engine (chosen)

Every engine acts on confirmed intent; in a chain the intent may arrive settled; results are fully settled and checked before they pass on.

**Advantages**

- Every engine works from what the member meant, not from its own reading of a request.
- Intent is confirmed once per chain, so the member is not asked the same thing at each step.
- Results reach the next engine or a commit already settled and checked, so downstream work builds on sound input.

**Disadvantages**

- Each engine must accept intent from upstream in a common form (`backlog:request-record`).
- An error in the intent settled upstream travels down the chain unless a later check catches it.

### Product's rule only

Keep acting on confirmed intent as one engine's standard.

**Advantages**

- Already written, with no change to other engines.

**Disadvantages**

- Other engines act on unconfirmed readings of their requests.
- Treats as one discipline's practice what is foundational to every engine.

### Each engine confirms intent for itself

Every engine confirms the member's intent when it is called, whatever ran before it.

**Advantages**

- Each engine checks the intent directly, with no reliance on an upstream engine.

**Disadvantages**

- In a chain the member is asked the same question at every step, though the intent was settled before the engine was called.

## Consequences

- The request record carries the confirmed intents, alongside the request they belong to.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
