---
backlog_item_uuid: 976cda7a-d97c-45ae-a20b-3a65d985b01c
backlog_item_slug: release-identity
title: "Release identity: a signed official list of engines and standard modules"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-25
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Due at the first public release"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 4d7229b9-2472-443f-993e-95e54033cedc, document_title: "Every document carries its own kind's identity fields"}
---

# Release identity: a signed official list of engines and standard modules

## What

At the first public release: an official list of engines and standard modules (UUID, slug, name, publisher; per release a version, digest and publish time), signed from the official repository; signed releases; an install-time check; forks that mint a new UUID and record what they forked; rotation of the signing identity; withdrawal of a release.

## Why It Matters

A name or a UUID is a claim, not proof. Without a signed list, an unofficial copy can reuse an official engine's name or UUID.

## Context to Resume

Found during: The kernel's early planning.

Design: a private working paper; `decision:2026-11-27-a-release-starts-fresh-and-goes-through-a-dedicated-release-repository` holds what is ruled. Not established: attestation availability by plan and visibility; whether signed tags alone suffice.

## Intended Shape

Standard modules are listed by the `module_uuid` their manifests already carry, minted like `engine_uuid`. The list lives in the official account's repository, append-only.
