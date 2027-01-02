---
backlog_item_uuid: c4d9d6eb-850a-4ff7-9365-a50bafc2af6d
backlog_item_slug: kernel-versioning
title: "Semantic versioning for the kernel"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Open-sourcing the kernel"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 1edf21d6-2e14-48eb-804a-0cd3cc0d85e1, document_title: "A dependent pull request may pin an unmerged kernel commit"}
---

# Semantic versioning for the kernel

## What

Release the kernel under semantic versions (`MAJOR.MINOR.PATCH`), so an engine pins a release and can tell from the version whether moving its pin can break it.

## Why It Matters

Today each engine pins the kernel at one commit (`registry:terms`, `kernel`), which says nothing about what changed between two commits. That suits a single maintainer moving fast; once others build engines on the kernel, they need to know whether a kernel update is safe to take.

## Context to Resume

Found during: The kernel's early planning.

- Until the kernel is open-sourced, commits are pinned: `decision:2026-11-25-the-kernel-is-pinned-by-commit-until-open-sourced`.
- Pinning an unmerged commit and when to revisit it once releases exist: `decision:2026-11-25-a-dependent-pull-request-may-pin-an-unmerged-kernel-commit` (When to revisit).
- Moving a pin: `backlog:kernel-pin-update`. Signed releases: `backlog:release-identity`.

## Intended Shape

Each kernel release carries a semantic version, as a git tag (`v{MAJOR}.{MINOR}.{PATCH}`) made when the kernel is open-sourced and on every release after, and release notes that name breaking changes. The scaffold pins a release, and `engine-lint` or the pin-update tool reports when a pinned release is behind.
