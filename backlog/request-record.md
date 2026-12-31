---
backlog_item_uuid: 993983d4-69fb-4b18-91a3-4f1f558be97d
backlog_item_slug: request-record
title: "A request record: the request, its intents and its attestations"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-27
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The steward's intake is built, or a second engine needs to cite a request"
concerns: [decision-records, session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# A request record: the request, its intents and its attestations

## What

A kernel record kind for a request: the request as made, the intents restated from it, the intake attestations, and the attestations that the request's checks completed. The intake questionnaire becomes part of it.

## Why It Matters

Steward, Software Design and Software Product documents already cite a planned kernel request record that does not exist. Changes link a request by its UUID (`decision:2026-11-26-the-kernel-document-kinds-and-their-fields`), so the request needs a home.

## Context to Resume

Found during: Planning, 2026-11-27.

- The intake questionnaire may become an overall request record holding the request, its intents, the intake attestations, and the attestations that the request's checks completed successfully.
- The request proposal was approved on 2026-11-29; the steward's Decision on separating asks from a conversation cites the planned record.
