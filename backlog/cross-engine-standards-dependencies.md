---
backlog_item_uuid: 561792f9-0186-47b5-a3b1-a907fc6bce10
backlog_item_slug: cross-engine-standards-dependencies
title: "Standards one engine selects that require standards in another"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-03
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A standard is found to require another engine's standard to be selected"
concerns: [standard-modules]
cites_decisions:
  - {document_kind: decision, document_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, document_title: "Standard modules are selected and composed by each group"}
---

# Standards one engine selects that require standards in another

## What

Find whether a standard one engine uses can require specific standards to be available to another engine (for example a design binding a responsibility to a named package type, which Implementation must then support), and if so, specify those dependencies efficiently and at scale.

## Why It Matters

If such dependencies exist and are not declared, one engine's selection can leave another unable to fulfil it.

## Context to Resume

Found during: Planning, 2026-12-03.

- How to specify these dependencies still needs thought; ideally they are not needed, but quality is not sacrificed to avoid them. To be considered with Fable agents.
- Standard module dependency chains: the draft Decision on finding and pinning selectable standards.
