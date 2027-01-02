---
backlog_item_uuid: 7da022b9-d426-49bc-b562-c62a6ef6f4e4
backlog_item_slug: module-lock-and-load-costs
title: "The costs of locking and loading standard modules, and a refused add that forgets its source"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A lock of more than a few hundred standard modules, or the next change to engine-module add"
concerns: [efficiency]
cites_decisions:
  - {document_kind: decision, document_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, document_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
---

# The costs of locking and loading standard modules, and a refused add that forgets its source

## What

Three costs and one defect measured while gathering standard modules: `engine-module lock` takes about 0.24 s a standard module (243 s for 1,000); every load digests every cached file (three quarters of load time, about 1.7 ms a standard module); a refused `add` forgets the source URL it was given.

## Why It Matters

Locks of hundreds of standard modules become slow to write and to load, and a member whose `add` is refused must give the URL again.

## Context to Resume

Found during: Measuring how the kernel gathers and loads standard modules, in the third standards-organization consideration.

- `decision:2026-12-02-modules-are-declared-pinned-and-loaded-by-the-kernel` § Consequences.
- Measured on one machine, local disk, synthetic standard modules, 2026-12-04.

## Intended Shape

A faster resolve per standard module, a digest checked once per cache write rather than every load, and the source written before resolution with the rest rolled back.
