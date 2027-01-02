---
backlog_item_uuid: 8a1006e3-3097-4d05-b110-dd8dd0115808
backlog_item_slug: an-engine-that-also-runs-as-a-module
title: "Whether an engine may also run as a standard module inside another engine"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-26
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A second engine needs the capability of another engine in session (Writing is the first case)"
concerns: [repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: 063c559d-026d-4e13-9cac-4caaadcb911a, document_title: "Discipline, standard module and engine"}
---

# Whether an engine may also run as a standard module inside another engine

## What

Decide whether an engine (Writing first) may also run in a minimized, specialized form as a standard module inside another engine, and whether that breaks separation of concerns.

## Why It Matters

Engines do not talk to each other directly; only a steward coordinates them. So using an engine directly, without a steward, may give limited capabilities; a standard module form could fill that gap.

## Context to Resume

Found during: Planning, 2026-11-26.

- Writing was raised earlier as possibly both an engine and a standard module, so that it could run, perhaps in a minimized and specialized form, within another engine. Whether that breaks separation of concerns is the question to answer.
- The standard module and engine outcomes: `decision:2026-11-25-discipline-module-and-engine`.
