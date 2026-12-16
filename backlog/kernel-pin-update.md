---
backlog_item_uuid: 3da42025-4b58-4100-b6a5-3540106c5562
backlog_item_slug: kernel-pin-update
title: "Moving an engine to a newer kernel commit"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
discovered_by: "The kernel's early planning"
trigger: "The first kernel change an existing engine needs"
concerns: [change-control]
related_records:
  - {record_kind: decision, record_uuid: 1edf21d6-2e14-48eb-804a-0cd3cc0d85e1, record_title: "A dependent pull request may pin an unmerged kernel commit"}
  - {record_kind: decision, record_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, record_title: "Engines are generated from one scaffold that pins the kernel"}
---

# Moving an engine to a newer kernel commit

## What

A way to move an engine's kernel pin forward: update the commit in `pyproject.toml`, relock, refresh the copied record templates, and show what changed.

## Why It Matters

An engine receives kernel changes only when its pin moves. Without a defined path, pins drift apart and the copied templates go stale.

## Context to Resume

The scaffold copies the kernel's record templates into each engine (`templates/records/`) for reading; `engine-record` renders from the pinned kernel's own templates, so a stale copy misleads a reader but not the tool. A copy's guidance lines are now brought to the pinned kernel's by `engine-migrate` and reported by `SHAPE_CURRENT` (`guideline:shapes-and-migrations` § Migrating, 5); its body is not. A pin-update process, planned in a private working paper, is the intended home. Until the kernel publishes releases, a pin may move to an unmerged kernel commit only under `decision:2026-11-25-a-dependent-pull-request-may-pin-an-unmerged-kernel-commit`.

## Intended Shape

An `engine-scaffold` subcommand, or a step in the pin-update process, that rewrites only kernel-owned files and refuses to touch anything an engine has changed. It runs `engine-migrate` after moving the pin, in the same pull request, as one Change marked as a correction (`guideline:shapes-and-migrations` § Migrating). It copies the kernel's record templates whole: every standardized kernel update to a template reaches an engine this way, not through `engine-migrate`. It does not rewrite existing records to a new template. That stays agents' work, done just in time, when a record is next edited, unless the repository sets `existing_records_follow_templates: in-the-same-run` (`guideline:shapes-and-migrations` § Migrating, 6). Then it takes `engine-migrate`'s work list before it overwrites the copies, since the list is computed from the copies as they were, and the session applies the list in the same pull request.
