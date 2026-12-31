---
backlog_item_uuid: 3790f642-c0a2-4d85-b3b6-523ee46ce162
backlog_item_slug: local-closed-question-model
title: "Experiment: train a closed-question model on local hardware"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-27
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "After launch, once local hardware able to train it is available"
concerns: [guardrails, privacy]
cites_decisions:
  - {document_kind: decision, document_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f, document_title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent"}
---

# Experiment: train a closed-question model on local hardware

## What

An experiment: train our own model to answer closed questions, run on local hardware, and compare it with the hosted service.

## Why It Matters

A local model keeps content on the member's machine and could take checks the hosted service cannot receive.

## Context to Resume

Found during: Planning, 2026-11-27.

- Which checks may go to typed judgment has to be tested. Training our own typed-judgment model may be worthwhile, but clearly after launch, as an experiment.
- What may be sent to which model: the two disclosure gates (`guideline:review-battery`).
