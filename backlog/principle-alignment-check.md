---
backlog_item_uuid: 7e271003-4b09-454a-b754-b44f5a66676b
backlog_item_slug: principle-alignment-check
title: "The alignment check: principles in tension, settled by the product's posture"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first real tension declared with a posture"
concerns: [standard-modules]
cites_decisions:
  - {document_kind: decision, document_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, document_title: "Principles are documents defined once, Decisions name the principles that ground them, and tensions are declared between two"}
---

# The alignment check: principles in tension, settled by the product's posture

## What

The check that, for one lock and the posture of the product it serves, every tension whose two principles are both named by locked standard modules has exactly one side leading, warning otherwise, and warning on a tension with no posture until a Decision in the selecting repository settles it. It reads the posture from its one home, the product's posture document (`products/{product_slug}/posture.yaml` in the workspace holding the product's documents), whose values come from the postures registry of the engine that defines them; nothing on the selection or the lock records it again.

## Why It Matters

Conflicting principles selected for one project are a warning sign unless the product's posture separates them cleanly. The check is specified and cannot run yet: no tension has yet been declared with a posture.

## Context to Resume

Found during: The third standards-organization consideration, on principles in tension.

- `decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` § Decision, points 5 to 7.
- The cheap sources of declarations are built: `principles_set_aside` and the `TENSION_UNDECLARED` notice.
- The check's correctness on fully declared tensions is true by construction; it has not met real tensions or postures.

## Intended Shape

A reader of the product's posture document, a structured "which leads" on the tension kind, and the check in `engine-module lock` and lint.
