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
trigger: "A pin move leaves an unresolved item, or the maintainer chooses how unresolved items are resolved"
concerns: [change-control]
related_records:
  - {record_kind: decision, record_uuid: 1edf21d6-2e14-48eb-804a-0cd3cc0d85e1, record_title: "A dependent pull request may pin an unmerged kernel commit"}
  - {record_kind: decision, record_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, record_title: "Engines are generated from one scaffold that pins the kernel"}
  - {record_kind: decision, record_uuid: 85728924-906f-4eea-abfd-15272900d664, record_title: "A kernel pin move refreshes only the scaffold files the engine left unchanged, and stops at anything without a clear path"}
---

# Moving an engine to a newer kernel commit

## What

The path is built: `engine-scaffold move-pin` and `refresh`, `engine-migrate --existing-records-follow-templates`, and the kernel's `move-kernel-pin` skill, which runs them in one pull request (`guideline:shapes-and-migrations` § Moving the Kernel Pin; why: `decision:2026-12-16-a-kernel-pin-move-refreshes-only-what-the-engine-left-unchanged-and-stops-at-anything-unclear`). What remains is resolving the items a pin move cannot settle: a scaffold file both the engine and the kernel changed, a file one side removed and the other changed, and a template work line that has more than one reading or whose content has no place in the new template. Today the skill stops on any of these, keeps the pull request a draft and lists each one with a stable ID.

## Why It Matters

An engine with an unresolved item cannot finish its pin move, so it stays on the old kernel, and every later kernel change waits behind the item.

## Context to Resume

- The fail-closed default is decided; how items are then resolved is not. The options are put to the maintainer as questions in the pull request that built the path: asking the owner by stable ID, a backlog item per line, holding the pin back, and a partial move.
- A file holding a value minted when the engine was created, such as a registry UUID, never matches the old kernel's rendering, so it shows as unresolved whenever its template changes. A rendering that read those values back from the engine's own file would settle most such cases.
- A repository that is not an engine has no `engine.yaml`, so `refresh` refuses it, and it moves its pin with `move-pin` and `engine-migrate` only (`backlog:every-repository-on-the-kernel-at-the-next-migration`).

## Intended Shape

Each kind of unresolved item has a defined resolution the skill can follow, or a defined owner it hands the item to, so that a pin move either finishes or leaves an item someone is responsible for.
