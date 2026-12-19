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
trigger: "A pin move leaves a file unresolved only because it holds a value minted when the engine was created"
concerns: [change-control]
related_records:
  - {record_kind: decision, record_uuid: 1edf21d6-2e14-48eb-804a-0cd3cc0d85e1, record_title: "A dependent pull request may pin an unmerged kernel commit"}
  - {record_kind: decision, record_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, record_title: "Engines are generated from one scaffold that pins the kernel"}
  - {record_kind: decision, record_uuid: 85728924-906f-4eea-abfd-15272900d664, record_title: "A kernel pin move refreshes only the scaffold files the engine left unchanged, and stops at anything without a clear path"}
---

# Moving an engine to a newer kernel commit

## What

The path is built: `engine-scaffold move-pin` and `refresh`, `engine-migrate --existing-records-follow-templates`, and the kernel's `migrate-to-kernel-version` skill, which runs them in one pull request (`guideline:shapes-and-migrations` § Moving the Kernel Pin; why: `decision:2026-12-16-a-kernel-pin-move-refreshes-only-what-the-engine-left-unchanged-and-stops-at-anything-unclear`). How unresolved items are settled is decided: `refresh` proposes a three-way merge for each file both sides changed, the agent delivering the migration settles what it can and checks every change went through, and each item left becomes one question to the owner while the pin is held. What remains is a scaffold file that holds a value minted when the engine was created, such as a registry UUID. It never matches the old kernel's rendering, so `refresh` reports it unresolved whenever its template changes, even where the engine changed nothing else, and an agent has to settle a merge the tool could have made.

## Why It Matters

Each such file costs every pin move an agent's check of a merge that carries no decision, and a reader of the pull request sees it among the files that do.

## Context to Resume

- The merge proposal for such a file is usually clean, since the minted line is the only difference on the engine's side.
- A repository that is not an engine has no `engine.yaml`, so `refresh` refuses it, and it moves its pin with `move-pin` and `engine-migrate` only (`backlog:every-repository-on-the-kernel-at-the-next-migration`).

## Intended Shape

The old and new renderings read each minted value back from the engine's own file, so a file whose only difference from the old rendering is a minted value counts as unchanged by the engine and is refreshed with that value kept.
