---
backlog_item_uuid: 953aeb6b-f8a0-45b5-af64-d3322edfec57
backlog_item_slug: private-standards-push-guard
title: "Private standards push only to approved locations"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-29
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first group keeps private standards"
concerns: [privacy, change-control]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 134d61e2-ed4b-40f6-af6c-440a4a7d8f29, document_title: "A check that each repository is still private until its release"}
---

# Private standards push only to approved locations

## What

A visibility setting for standards, open or private, set for a whole organization with overrides per engine or per standard. Private standards list their approved remotes; an agent's push of them anywhere else is stopped.

## Why It Matters

It keeps an agent from accidentally releasing proprietary standards publicly.

## Context to Resume

Found during: Planning, 2026-11-29.

- An agent's git push of updates is stopped unless it goes to the pre-approved location, to prevent accidentally releasing proprietary information publicly. It could be a configuration setting applying to the entire organization.
- An earlier note said this was harvested as a kernel backlog item; none existed until this one.
