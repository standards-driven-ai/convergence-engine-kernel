---
backlog_item_uuid: 69ec86c1-2fc7-4b54-82a8-cea9a13ebf16
backlog_item_slug: shared-local-kernel-store
title: "An optional shared local store holding several kernel versions, with each engine pinned to one"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-23
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Many engines installed on one device make per-engine kernel copies a noticeable disk cost"
concerns: [efficiency, change-control]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 3da42025-4b58-4100-b6a5-3540106c5562, document_title: "Moving an engine to a newer kernel commit"}
---

# An optional shared local store holding several kernel versions, with each engine pinned to one

## What

Each engine vendors its own kernel today. An optional shared local store would hold several kernel versions at once, with each engine pointed at one, possibly following the latest minor or patch version as its pin allows.

## Why It Matters

A device with thousands of engines would hold thousands of kernel copies. Vendoring per engine stays the default because it avoids the breakage a global install causes when one project wants an update another does not.

## Context to Resume

Found during: Planning, 2026-11-23.

- Vendoring per engine is excellent; a store of several versions might be a worthwhile optimization, but one that is easy to add later.
- Pins: `backlog:kernel-pin-update`; versions: `backlog:kernel-versioning`.
