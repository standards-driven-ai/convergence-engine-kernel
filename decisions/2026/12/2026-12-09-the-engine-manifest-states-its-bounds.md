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
related_records:
  - {record_kind: decision, record_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, record_title: "Engines cite only the kernel and the standards they select, and state their own boundaries"}
---

# The engine manifest states its bounds, each under a stable slug

## Challenge Statement

`decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` § Consequences rules that the engine manifest gains `bounds` and that an overlap check is built over the engines of a published list. Neither existed: the engine identity had no `bounds` field, so lint refused one, and an engine that states what it will not do (the software-product engine names its own in its scope guideline) could not put it where a steward routing by result kind reads. An ask outside an engine's bounds is then routed to it and bounced, and a misroute cannot say which bound it crossed. The steward also read each catalogued engine's result kinds through private parts of the kernel's catalog cache.

## Decision

- **`bounds` is added to the engine identity manifest now**, as an optional field: in its registry row, the `ENGINE_IDENTITY` lint, the catalog where `produced_result_kinds` is catalogued, and the engine-catalog reader.
- **`bounds` is a list of short statements of what the engine will not do**, each under a stable slug, so that a misroute can name the bound it crossed. Its shape follows the manifest's existing precedent.
- **The overlap check** that Decision names is added.
- **A public reader** returns an engine's produced result kinds and bounds from the catalog cache.

The shape and the check: `artifact-types/registry.md` § Engine Identity and `guideline:finding-what-other-engines-provide` § Bounds and Overlap.

## Rationale

The field and its check were already ruled; what was missing was the field itself. A bound named by a stable slug lets a misroute name the bound it crossed, and a public reader lets the steward route by what each engine produces and refuses without depending on the cache's private parts.

**When to revisit:** when owned record kinds or action kinds are stated in the manifest and can join the overlap check.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- An engine may state its bounds in `engine.yaml`; the software-product engine can move its own there.
- The catalog cache is rebuilt empty once, as its schema changes.
- The steward reads result kinds and bounds through the public reader and drops its use of the cache's private parts.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
