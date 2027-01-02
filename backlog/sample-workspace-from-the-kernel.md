---
backlog_item_uuid: f5c3f77a-15f7-4d50-a254-154b8db77268
backlog_item_slug: sample-workspace-from-the-kernel
title: "A template workspace the kernel generates, to start a group or test an engine from"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "After launch"
concerns: [repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, document_title: "Engines are generated from one scaffold that pins the kernel"}
---

# A template workspace the kernel generates, to start a group or test an engine from

## What

A template or sample workspace that the kernel generates, as `engine-scaffold create` generates an engine repository today: the folders, `workspace.yaml`, `group-configuration.yaml`, members, grants and backlog that a group's workspace needs, filled with invented example documents.

## Why It Matters

A new group, or a test of an engine, starts today from an existing workspace or by hand, which copies one group's choices and risks carrying its private content. A generated workspace gives every group the same starting shape, gives tests a workspace that holds no personal data, and shows a newcomer what a workspace holds.

## Context to Resume

Found during: The transition audit, 2026-12-08.

- `engine-scaffold` has one command, `create`, for engine repositories (`decision:2026-11-25-engines-are-generated-from-one-scaffold`); nothing generates a workspace.
- No link from an official repository to any real workspace is allowed, so the sample must be invented, never derived from a group's own workspace.
- Related: `backlog:assumptions-test-project` (a test project) and `backlog:files-go-to-the-home-their-kind-fits` (each folder's stated definition, which a generated workspace would carry).

## Intended Shape

An `engine-scaffold` command that writes a workspace skeleton from kernel templates, with a sample mode that adds invented example documents, linted clean by `engine-lint`, and tests that the generated workspace passes lint and holds no personal data.
