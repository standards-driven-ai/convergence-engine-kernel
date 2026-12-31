---
backlog_item_uuid: a1e586f1-e906-4e2b-a813-3219980dc425
backlog_item_slug: default-threat-modelling-method
title: "Decide a default threat-modelling method for technical designs"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Before a standard first requires a threat model of a technical design"
concerns: [standard-modules, guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: c20daaaf-f59e-4e03-af0f-afad49ad8acf, document_title: "Standards live in guidelines, and Decisions explain them"}
---

# Decide a default threat-modelling method for technical designs

## What

No standard names a default method for threat-modelling a technical design, so each design that needs one picks its own, or none. Decide whether there is a default and, if so, which: STRIDE, or an alternative such as PASTA, LINDDUN (for privacy threats), attack trees, or a lighter checklist sized to the design.

## Why It Matters

Two sessions modelling the same design with different methods would find different threats and could not be compared, and a reviewer could not check a threat model against a method nobody named. Until a default exists, a design's threat model is whatever its author chose.

## Context to Resume

Found during: Planning, 2026-12-08.

- No default is set now, on purpose: no design standard yet requires a threat model.
- Weigh each method by what it finds, its cost per design, whether an agent can apply it consistently, and whether a guardrail can check its result. Every claim about a method is cited to its owning source when this is taken up.
- The default may be per kind of design (a service, a data pipeline, a client application), overridable by a group as other standards are.

## Intended Shape

A Decision weighing STRIDE against the alternatives, and a guideline in the design standards naming the default and when a design needs a threat model, with a guardrail if the result proves checkable.
