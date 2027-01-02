---
backlog_item_uuid: d0786296-ae64-4cb3-83cb-120faf5a68d8
backlog_item_slug: saved-version-index-in-ci
title: "A saved version index in continuous integration, and the Change check on every pull request"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A result cites a commit older than the range continuous integration fetches, or the first Change record is written"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release"}
---

# A saved version index in continuous integration, and the Change check on every pull request

## What

Two pieces wait for continuous integration: restoring a saved version index and catching it up, and running `task versions -- check-changes --base BASE` on every pull request.

## Why It Matters

Continuous integration checks out one commit, so it cannot build the index from history or read a pull request's range. Without the Change check, a Change's declared documents and its commits can disagree unnoticed until `task versions -- agreement` runs locally.

## Context to Resume

Found during: The versioning consideration's implementation plan.

`decision:2026-12-08-the-kernel-keeps-a-local-version-index`. A catch-up costs about 0.2 milliseconds a commit; a first build costs minutes at 1,000,000 commits, so CI never builds one from nothing. Until a saved index exists, a check reads only citations whose commit lies inside the range CI fetched and reports older ones as unchecked (`READ_AT_UNCHECKED`).

## Intended Shape

The scaffold's workflow fetches the pull request's range plus its base and runs `check-changes` once Change records are written; a cached index keyed by the default branch's tip is restored and caught up when a result first cites a commit older than the fetched range.
