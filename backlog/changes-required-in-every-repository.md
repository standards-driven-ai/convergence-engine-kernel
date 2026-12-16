---
backlog_item_uuid: 708df53b-36c5-486a-bbaf-9c69d9425f5a
backlog_item_slug: changes-required-in-every-repository
title: "Changes required in every repository"
record_schema_version: 2
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "Building Change trailers, 2026-12-15"
trigger: "This kernel's Change support is merged and each repository's kernel pin includes it"
concerns: [change-control]
cites_decisions:
  - {record_kind: decision, record_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, record_title: "Each commit names its one Change by trailer, chosen by a fixed rule"}
  - {record_kind: decision, record_uuid: 5f9f2d1b-4859-42c0-9da2-4dfdb027db2d, record_title: "A squash commit carries a trailer for each Change, and Changes store their paths only where squash merging is on"}
---

# Changes required in every repository

## What

Turn `changes_required: true` on in the kernel, every engine, the standards repository and every workspace, and set `squash_merge_allowed` to match each host's merge buttons. The maintainer ruled Changes required everywhere once support is built and tested (`decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers`); this kernel builds the support and leaves `changes_required` off in its own configuration.

## Why It Matters

Until it is on, a commit with no Change is still made, so a repository's history can hold work no Change explains, and `CHANGE_COMMIT_TRAILED` reports nothing there.

## Context to Resume

- The support: `guideline:changes-and-commits`; a scaffolded engine already starts with it on.
- A repository's commits before the switch carry no trailer and are never rewritten once pushed; `engine-lint commits` reads only the ranges after it.
- `squash_merge_allowed` is set with each host's merge settings when the steward is initialized (`guideline:changes-and-commits` § Merge Policy; why: `decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on`); until that is built, the rollout sets it by hand.

## Intended Shape

For each repository, on its own branch and pull request: move the kernel pin to a commit with this support, run `task install` so git uses `.githooks/commit-msg`, set `changes_required: true` (and `squash_merge_allowed`), and add the `commits` workflow from the scaffold's templates. The kernel's own switch is the last step of the kernel's rollout.

In the steward's repository, on its own pull request: its initialization sets `squash_merge_allowed` in each repository's `.engine-lint.yaml` to match the host's merge settings. Trigger: the steward pins this kernel's support. Until then the rollout sets it by hand.
