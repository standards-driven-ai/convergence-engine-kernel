---
backlog_item_uuid: 4c39644f-0e75-448e-8b10-997b01966700
backlog_item_slug: trade-off-criteria-template
title: "A trade-off criteria template: Fixed Guarantees, Firm Qualities, Flexible Refinements"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "The first template or guideline that ranks trade-offs"
concerns: [standards-packages, documentation]
cites_decisions:
  - {record_kind: decision, record_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, record_title: "Standards packages are selected and composed by each group"}
---

# A trade-off criteria template: Fixed Guarantees, Firm Qualities, Flexible Refinements

## What

A template in the kernel for the criteria a standard or guideline weighs, in the three tiers `decision:2026-11-25-trade-off-criteria-fall-in-three-tiers` rules: Fixed Guarantees, Firm Qualities and Flexible Refinements.

## Why It Matters

When two criteria pull against each other, a session needs to know which yields; until the template exists, each standard states its tiers its own way.

## Context to Resume

Found during: The kernel's early planning.

- The tiers and their rules: `registry:trade-off-tiers`; the reasons for their names: `decision:2026-11-25-trade-off-criteria-fall-in-three-tiers`.
- Its home within `templates/` is open: `templates/records/` holds record templates only.

## Intended Shape

A template that a standard or guideline fills with its own criteria under the three tiers, each Firm Quality in priority order, with a place to cite the Decision behind any deviation from a quality and the log of deviations from a refinement.
