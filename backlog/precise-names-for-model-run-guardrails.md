---
backlog_item_uuid: 42b21178-0908-4ece-87ff-d26906f32f9a
backlog_item_slug: precise-names-for-model-run-guardrails
title: "More precise names for the kinds of model-run guardrails"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-02
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Two or more kinds of model-run guardrail need telling apart in a standard or a tool"
concerns: [vocabulary, guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f, document_title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent"}
---

# More precise names for the kinds of model-run guardrails

## What

Name the kinds of model-run guardrails more precisely than the umbrella term.

## Why It Matters

Different kinds of model-run guardrail cost and assure different things; one name hides that.

## Context to Resume

Found during: Planning, 2026-12-02.

- Model-run guardrails is an acceptable name for checks that are not closed questions and for the wider framing, though more precise names for the kinds of checks would be good eventually.
- The names in force: `decision:2026-12-02-guardrails-are-rule-based-closed-question-or-model-run-and-posture-replaces-stance`.
