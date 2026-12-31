---
backlog_item_uuid: 10d7fe38-1c08-4669-9a36-e378a0551700
backlog_item_slug: principles-ground-decisions
title: "Mark each Decision with the principles that ground it"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-03
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The principles are defined as a shared standard"
concerns: [decision-records]
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# Mark each Decision with the principles that ground it

## What

Each Decision names the principles that ground it, by reference. Principles are defined once and referenced by standards rather than stored with each standard. Conflicting principles selected for one project are flagged unless cleanly separated by conflicting states of posture.

## Why It Matters

Principles were meant to anchor Decisions. Marked, they show why a Decision holds and let a check find Decisions that rest on principles a project did not select.

## Context to Resume

Found during: Planning, 2026-12-03.

- Principles were meant from the start to anchor Decisions; if they do not yet, they should. Decisions should be marked with the Principles that ground them, and other uses of Principles not yet benefited from are welcome contributions.
- The kernel's Decision kind has no field for it today.
