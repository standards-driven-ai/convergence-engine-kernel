---
backlog_item_uuid: 9f7b72c0-869d-47f1-912c-48423741e0d4
backlog_item_slug: maintenance-branches-in-many-module-repositories
title: "The maintenance-branch procedure and its check for repositories of many standard modules"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first 1.0.0 release that has a successor"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release"}
---

# The maintenance-branch procedure and its check for repositories of many standard modules

## What

The procedure for a maintenance branch of a repository holding many standard modules, and its check that a patch release touches only its standard module.

## Why It Matters

A maintenance branch made from one standard module's tag carries every other standard module at that old state, so a patch could silently change another standard module's release.

## Context to Resume

Found during: The versioning consideration's implementation plan.

`guideline:versioning` § Old Release Lines. Not tested: the branch is named for the standard module and major, and a check confirms a patch release touches only that standard module's directory.

## Intended Shape

A documented procedure (make the branch from the tag, pick the fix back, tag the patch) and a lint or release check over the patch's range that refuses paths outside the standard module.
