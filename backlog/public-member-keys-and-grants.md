---
backlog_item_uuid: 5611f608-152d-40f0-8e80-b553d3d6b271
backlog_item_slug: public-member-keys-and-grants
title: "Publish members' public keys and grants in a public repository"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "the first outside contributor who needs to sign"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability"}
---

# Publish members' public keys and grants in a public repository

## What

Publish the member documents (with their public signing keys) and the grants of those who sign in public repositories in a public repository, so a person outside the group can become a member, and anyone holding a clone can check a mark's grant chain and statement signatures.

## Why It Matters

The official repositories are linked to no workspace, so their marks name no grant and anyone's clone lints clean; entitlement behind those marks rests on signed statements, whose keys sit in member documents no outsider can see. That is enough while only members inside the group sign; an outside contributor who must sign has no member document anyone can see and no grant anyone can check.

## Context to Resume

Found during: the launch round's check of lint in a public clone.

`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` § Decision, Checking a grant, and its ruling on where signing keys are published: members who contribute to public repositories publish their public keys in public repositories; for private repositories, keys may be published somewhere private the members can reach. `guideline:members-and-grants` says how lint and the ratify tool read the workspace. A member's UUID is never derived from a key.

Meanwhile the members-and-grants gate does not apply in an official repository: GitHub permissions and signed commits govern there for now (`guideline:members-and-grants` § Where Members and Grants Are Read, 1). A named public home is what would let the gate apply there.

## Intended Shape

A public repository holding the public member documents and grants, named as the members-and-grants home of the public repositories (or a second, public home beside the private one), with lint and the gate reading it from a clone outside the group.
