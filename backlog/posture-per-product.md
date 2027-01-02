---
backlog_item_uuid: 5558c399-d7d2-4643-a4a1-5876bd7a948d
backlog_item_slug: posture-per-product
title: "A selectable posture per product that guides assumptions"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-27
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Software Product defines its first standards that need a posture"
concerns: [standard-modules, vocabulary]
cites_decisions:
  - {document_kind: decision, document_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, document_title: "Standard modules are selected and composed by each group"}
---

# A selectable posture per product that guides assumptions

## What

Generalize the first engine's posture (formerly stance): a registered, selectable posture that guides the assumptions agents make, set per product rather than per group. For example, performant, scalable and secure, against as soon as possible for product-market fit.

## Why It Matters

The same group runs products at different stages; one posture for the group would push every product the same way.

## Context to Resume

Found during: Planning, 2026-11-27.

- The concept could be useful more generally, might be renamed, and might vary per product rather than per group; it is worth registering and applying.
- The 2026-12-03 versioning ruling refers to a project posture weighing short-term wins and experiments against long-term results.
- Software Product has the first per-product postures, ratified 2026-12-06: the postures registry (`registries/postures.md` in `software-product-convergence-engine`) holds `long-term` and `experimental`, where a product records its choice (`products/{product_slug}/posture.yaml`), and how engines read it. The shape of a posture and the workspace override rule are now the kernel's (`guideline:postures`). What remains here: a lint check of an engine's or workspace's postures registry against that shape, and a kernel way for any engine to read the posture in force for the work at hand.
