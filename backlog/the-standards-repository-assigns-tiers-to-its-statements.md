---
backlog_item_uuid: 2b5d5f6d-4af2-4b1f-b6b1-1cfb1848435c
backlog_item_slug: the-standards-repository-assigns-tiers-to-its-statements
title: "The standards repository assigns a tier to each of its statements"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-31
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "An agent asks about an overturn that a statement in no tier would have settled, or the standards repository's owners take up tiering"
concerns: [session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: 446435f8-0437-4134-a537-ff2619464daf, document_title: "Trade-off criteria fall in three tiers: Fixed Guarantees, Firm Qualities, Flexible Refinements"}
  - {document_kind: decision, document_uuid: d32bf388-83f1-419a-b777-612071c43cf5, document_title: "A live Assumption is locked, and overturning it is asked"}
---

# The standards repository assigns a tier to each of its statements

## What

Many of the standards repository's guidelines place no statement in a tier of `registry:trade-off-tiers`; the HTTP APIs module's endpoint guideline places none. Under the Assumptions lock, an agent may overturn an Assumption and tell, rather than ask, only on a statement that is a fixed guarantee or a firm quality (`decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`, rule 11), so a statement in no tier always leads to an ask.

## Why It Matters

Each untiered statement costs the member an ask that a tier would have spared where the facts give one answer. Tiering also tells every reader how firm a statement is, beyond the lock's use of it.

## Context to Resume

The lock's worked test of 2026-12-31 found `http-apis#put-for-bounded-slots` untiered, so it asks even where the recorded facts give exactly one answer. Considered and set aside: treating every statement of an untiered guideline as a fixed guarantee, which would let an agent tell on statements their authors never ranked. The tiers are the standards repository's owners' to assign; the kernel only reads them. Open: whether lint in the standards repository should report a statement with no tier.

## Intended Shape

Each statement of the standards repository's guidelines carries a tier, assigned by its owners through that repository's own Changes; a statement that is guidance only says so. The kernel changes nothing: the lock already reads the tier.
