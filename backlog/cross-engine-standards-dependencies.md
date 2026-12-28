---
backlog_item_uuid: 561792f9-0186-47b5-a3b1-a907fc6bce10
backlog_item_slug: cross-engine-standards-dependencies
title: "Standards one engine selects that require standards in another"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-03
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "A standard is found to require another engine's standard to be selected"
concerns: [standards-packages]
cites_decisions:
  - {record_kind: decision, record_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, record_title: "Standards packages are selected and composed by each group"}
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
