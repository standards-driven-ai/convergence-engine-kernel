---
backlog_item_uuid: 993983d4-69fb-4b18-91a3-4f1f558be97d
backlog_item_slug: request-record
title: "A request record: the request, its intents and its attestations"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-27
trigger: "The steward's intake is built, or a second engine needs to cite a request"
concerns: [decision-records, session-conduct]
cites_decisions:
  - {record_kind: decision, record_uuid: f380b5b6-3310-4dea-a305-a71944883c33, record_title: "The kernel's record kinds and their fields"}
---

# A request record: the request, its intents and its attestations

## What

A kernel record kind for a request: the request as made, the intents restated from it, the intake attestations, and the attestations that the request's checks completed. The intake questionnaire becomes part of it.

## Why It Matters

Steward, Software Design and Software Product records already cite a planned kernel request record that does not exist. Changes link a request by its UUID (`decision:2026-11-26-the-kernel-record-kinds-and-their-fields`), so the request needs a home.

## Context to Resume

Found during: Planning, 2026-11-27.

- The intake questionnaire may become an overall request record holding the request, its intents, the intake attestations, and the attestations that the request's checks completed successfully.
- The request proposal was approved on 2026-11-29; the steward's Decision on separating asks from a conversation cites the planned record.
