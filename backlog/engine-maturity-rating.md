---
backlog_item_uuid: 5b39cb82-cd42-4f02-918c-006b358e1917
backlog_item_slug: engine-maturity-rating
title: "A maturity rating for engines, in a few clearly demarcated grades"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A second engine is released, or users ask which engines to rely on"
concerns: [standard-modules]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 976cda7a-d97c-45ae-a20b-3a65d985b01c, document_title: "Release identity: a signed official list of engines and standard modules"}
---

# A maturity rating for engines, in a few clearly demarcated grades

## What

A scale of a few clearly demarcated grades for an engine's maturity, from available for testing but not recommended, through verified standards supporting a happy path for at least one type of case (a content site, a local app, a platform on one stack), to widely available with deep, broad verified standards successfully supporting many users over a span of time.

## Why It Matters

People choosing an engine need to know how far it can be relied on, and the grades give engine authors a clear path.

## Context to Resume

Found during: Planning, 2026-11-28.

- The idea: a maturity rating for engines, on a scale with a few clearly demarcated grades.
