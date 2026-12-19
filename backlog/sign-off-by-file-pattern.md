---
backlog_item_uuid: ee21bd8d-d06c-486c-9e8d-2fa0ed87a464
backlog_item_slug: sign-off-by-file-pattern
title: "Sign-off required by file-name pattern"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-07
discovered_by: "Rulings on per-Change signatures and cascading configuration"
trigger: "A group needs sign-off on some file types within a subtree and not others, such as Decisions and policies but not notes, that directories alone cannot separate"
concerns: [change-control]
related_records:
  - {record_kind: decision, record_uuid: 35b870ed-c707-4535-a884-868858a11cd1, record_title: "Configuration cascades by directory, the deepest file deciding"}
  - {record_kind: decision, record_uuid: 6c5a68c0-c7a3-44f6-9652-26ce39427a7d, record_title: "A guardrail may run only where nobody signs each Change"}
---

# Sign-off required by file-name pattern

## What

`change_signer` resolves by directory only (`decision:2026-12-07-configuration-cascades-by-directory`), so a subtree requires a signature for every file in it or for none. A group cannot require sign-off for one kind of file, such as Decisions, guidelines or policies, while letting other files beside them, such as notes or logs, merge on the guardrail's pass.

## Why It Matters

Sections rarely hold one kind of file. Without patterns a group either signs the notes beside its policies, spending a member's time where nothing needs it, or moves files into directories shaped by sign-off rather than by their subject. Known gap meanwhile: a group separates such files by directory, or signs the whole subtree.

## Context to Resume

The resolver is `src/convergence_engine_kernel/settings/resolution.py`; `review/sign_off.py` resolves each path by its own setting, and a Change needs a signature only for the paths whose setting requires one. Pattern syntax should follow `review.surfaces` (`review/surfaces.py`: `dir/**`, a slash-less glob for a root file), so a reader learns one syntax.

## Intended Shape

Defined target: a cascading key in the `review` section, valid in the root's and any folder's `.engine-settings/group-managed/review.yaml`, such as `change_signer_by_pattern: [{paths: ["*.md", "policies/**"], signer: person}]`, its globs relative to the file's own directory. For each changed path the deepest file wins as today; within one file the first matching pattern decides, and a path no pattern matches takes the file's `change_signer`. Each path still takes its own setting. Described in `registry:configuration-keys` § review and in `settings-keys.yaml`, tested positive and negative per pattern, nested, and across a mixed Change.
