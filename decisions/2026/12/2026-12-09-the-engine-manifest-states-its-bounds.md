---
decision_uuid: b9fe2838-0d10-4bb8-b784-8ad73a13fd2d
decision_slug: 2026-12-09-the-engine-manifest-states-its-bounds
title: "The engine manifest states its bounds, each under a stable slug"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [repository-structure]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T11:43:50Z"}
revises:
  - {record_kind: decision, record_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, record_title: "Engines cite only the kernel and the standards they select, and state their own boundaries", section: Decision}
  - {record_kind: decision, record_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, record_title: "Engines cite only the kernel and the standards they select, and state their own boundaries", section: Consequences}
---

# The engine manifest states its bounds, each under a stable slug

## Challenge Statement

`decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` rules that the engine manifest gains `bounds`, stating an engine's boundaries checkably (owned record kinds, result kinds produced, action kinds), and that a check over the engines of a published list fails when two engines' boundaries overlap; it leaves `bounds` and the definition of overlap to be designed. Neither existed: the engine identity had no `bounds` field, so lint refused one, and an engine that states what it will not do in a guideline of its own could not put it where a steward routing by result kind reads. An ask outside an engine's bounds is then routed to it and bounced, and a misroute cannot say which bound it crossed. The catalog cache also offered no public reader of each catalogued engine's result kinds.

## Decision

- **`bounds` is added to the engine identity manifest now**, as an optional field: in its registry row, the `ENGINE_IDENTITY` lint, the catalog where `produced_result_kinds` is catalogued, and the engine-catalog reader.
- **`bounds` is a list of short statements of what the engine will not do**, `{bound_slug, statement}`, each under a stable slug, so that a misroute can name the bound it crossed. Bounds are statements for routing and are not compared.
- **The overlap check compares produced result kinds**: two engines of a published list that produce the same result kind overlap. It runs when a list's catalog is generated and when a steward installs an engine. This revises the earlier Decision's `bounds`, which was to hold the checkable facts the check compares.
- **A public reader** returns an engine's produced result kinds and bounds from the catalog cache.

The shape and the check: `artifact-types/registry.md` § Engine Identity and `guideline:finding-what-other-engines-provide` § Bounds and Overlap.

## Rationale

Produced result kinds are already stated, checkably, in `produced_result_kinds`, so the overlap check can be built on them now; owned record kinds and action kinds are not yet stated anywhere a check could read. Keeping `bounds` as prose lets an engine say what it will not do in words a router and a person both read, without waiting for those facts. A public reader lets the steward route by what each engine produces and refuses without depending on the cache's private parts.

**When to revisit:** when owned record kinds or action kinds are stated in the manifest and can join the overlap check.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- An engine may state its bounds in `engine.yaml`; an engine that states them elsewhere, such as in a guideline, can move them there.
- The catalog cache is rebuilt empty once, as its schema changes.
- An engine that reads result kinds from the cache's private parts moves to the public reader.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
