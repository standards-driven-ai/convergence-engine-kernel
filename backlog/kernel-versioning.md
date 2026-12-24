---
backlog_item_uuid: c4d9d6eb-850a-4ff7-9365-a50bafc2af6d
backlog_item_slug: kernel-versioning
title: "Semantic versioning for the kernel"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
trigger: "Open-sourcing the kernel"
concerns: [change-control]
cites_decisions:
  - {record_kind: decision, record_uuid: 1edf21d6-2e14-48eb-804a-0cd3cc0d85e1, record_title: "A dependent pull request may pin an unmerged kernel commit"}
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
