---
backlog_item_uuid: 4c39644f-0e75-448e-8b10-997b01966700
backlog_item_slug: trade-off-criteria-template
title: "A trade-off criteria template: Fixed Guarantees, Firm Qualities, Flexible Refinements"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first template or guideline that ranks trade-offs"
concerns: [standard-modules, documentation]
cites_decisions:
  - {document_kind: decision, document_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, document_title: "Standard modules are selected and composed by each group"}
---

# A trade-off criteria template: Fixed Guarantees, Firm Qualities, Flexible Refinements

## What

A template in the kernel for the criteria a standard or guideline weighs, in the three tiers `decision:2026-11-25-trade-off-criteria-fall-in-three-tiers` rules: Fixed Guarantees, Firm Qualities and Flexible Refinements.

## Why It Matters

When two criteria pull against each other, a session needs to know which yields; until the template exists, each standard states its tiers its own way.

## Context to Resume

Found during: The kernel's early planning.

- The tiers and their rules: `registry:trade-off-tiers`; the reasons for their names: `decision:2026-11-25-trade-off-criteria-fall-in-three-tiers`.
- Its home within `templates/` is open: `templates/documents/` holds document templates only.

## Intended Shape

A template that a standard or guideline fills with its own criteria under the three tiers, each Firm Quality in priority order, with a place to cite the Decision behind any deviation from a quality and the log of deviations from a refinement.
