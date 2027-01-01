---
backlog_item_uuid: 0c9e82b4-a5b2-4c7f-869f-ae30451cc8ff
backlog_item_slug: remove-the-old-configuration-layout-reader
title: "Remove the reader of the configuration layout before the configuration directory"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-19
discovered_by: "Moving settings into the configuration directory without a straddle"
trigger: "When every group workspace has moved its kernel pin past the configuration directory"
concerns: [change-control]
related_records:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
---

# Remove the reader of the configuration layout before the configuration directory

## What

Remove the reader of the layout before `.engine-configuration/`: the reading of a group workspace's `group-configuration.yaml` through the move (`settings/sources.py`, `_old_group_place`), and of a checkout's git-ignored local files of the old layout (`_local_reader`).

## Why It Matters

Until it is removed, two layouts are read, and a group workspace can stay on the old one indefinitely without anyone noticing.

## Context to Resume

- Every repository's own files move in the pull request that moves its kernel pin (`engine-migrate`), so needs no straddle. A group workspace is read by other repositories' kernels, which may move first, so the new reader also reads a group workspace still in the old layout (`decision:2026-12-19-every-configuration-key-is-read-through-one-layered-resolver-from-one-configuration-directory`, 8).
- A git-ignored local file never travels in a pull request, so each checkout's is read through the move until that checkout runs `engine-migrate`.
- The group workspace moves its pin last; after it has, the straddle is removed.

## Intended Shape

- The two readers and their tests are deleted; `engine-migrate` keeps the move itself, for a repository that skipped a version.
- A working tree or a group workspace still in the old layout is refused, naming `engine-migrate`.
- The old local files' ignore lines (`.engine-review.local.yaml`, `.engine-harness.local.yaml`) are dropped from the kernel's `.gitignore`; `engine-migrate` leaves them in place until then, since another checkout keeps its old file until it moves it.
