---
decision_uuid: 650bdda9-2838-4613-8721-506192f6d5ec
decision_slug: 2026-12-15-a-fired-trigger-makes-a-backlog-item-ready
title: "A trigger that has fired makes a backlog item ready, and is not kept as a trigger"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [decision-records]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
related_records:
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records"}
---

# A trigger that has fired makes a backlog item ready, and is not kept as a trigger

## Challenge Statement

A backlog item's `trigger` says what makes it worth doing (`artifact-types/registry.md` § Backlog Item). Items were written with triggers that had already happened when the item was written, or that happened later and stayed in the field. Such an item reads as waiting when nothing is left to wait for, so ready work sits unstarted.

## Decision

1. **A trigger that has fired, and does not depend on later or repeated occurrences, is not kept as a trigger.** The item is ready: its `trigger` becomes `on-request`, or the item is done now where `guideline:session-conduct` § Finishing the Work says to.
2. **A trigger that counts occurrences, or waits for one that may recur, stays** until its condition holds.

The rule: `guideline:writing-records` § What Gets Recorded.

## Rationale

A trigger exists to say when an item stops waiting. Once a single event has happened, keeping it as a trigger says the opposite of the truth. A trigger that counts occurrences ("when three engines need it") is still waiting after the first, so only a fired, one-time trigger is cleared.

**When to revisit:** if `on-request` items pile up after triggers fire, which would call for a distinct "ready" marking.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:writing-records` § What Gets Recorded states the rule.
- Existing items whose triggers have fired are updated when next touched; no sweep is made.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
