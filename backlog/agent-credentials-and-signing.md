---
backlog_item_uuid: 4a3d914f-2ba6-42f7-815a-f3851df89d17
backlog_item_slug: agent-credentials-and-signing
title: "Agent access to credentials, and signing across trust boundaries"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-24
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Soon after open-sourcing, or earlier; not gated on another trigger"
concerns: [privacy, change-control]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 976cda7a-d97c-45ae-a20b-3a65d985b01c, document_title: "Release identity: a signed official list of engines and standard modules"}
---

# Agent access to credentials, and signing across trust boundaries

## What

- Signing across trust boundaries: requests that go over a network, or between different people on one machine, are signed. On one machine for one person, signing is optional. Adopt an existing, proven mechanism rather than inventing one; consider per-session keys held in memory, with the steward tracking the public key, if cheap; settle how long keys live and whether a handshake is needed.
- Agents keep SSH access for git pushes for now. Plan how agents' access to SSH sockets and other credentials they should not reach is managed, configurable for others, and how agents sign safely later.
- Per-engine operating-system users are a deep backlog idea; untrusted people on one computer are out of scope now.

## Why It Matters

A member may need this the day the engines are public. A key an agent can reach is a key a rogue or misdirected agent can use.

## Context to Resume

Found during: Planning, 2026-11-24.

- Signing is a requirement when requests go over a network; on the same machine signing is acceptable but less necessary. The item does not wait for a trigger, since someone could face this situation as soon as the code is open-sourced.
- Signed releases and lists: `backlog:release-identity`.
