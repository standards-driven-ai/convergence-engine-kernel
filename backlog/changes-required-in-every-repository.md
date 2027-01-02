---
backlog_item_uuid: 708df53b-36c5-486a-bbaf-9c69d9425f5a
backlog_item_slug: changes-required-in-every-repository
title: "Changes required in every repository"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "This kernel's Change support merges; then each public official repository moves its pin"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, document_title: "Each commit names its one Change by trailer, chosen by a fixed rule"}
  - {document_kind: decision, document_uuid: 5f9f2d1b-4859-42c0-9da2-4dfdb027db2d, document_title: "A squash commit carries a trailer for each Change, and Changes store their paths only where squash merging is on"}
---

# Changes required in every repository

## What

Bring every public official repository (each engine and the standards repository) onto this kernel's Change support once it merges. `changes_required` is on by default (`decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers`), so a repository is affected only when it moves its kernel pin: the pull request that moves the pin installs the hooks and records the repository's first Change. Workspaces follow, each when it moves its pin.

## Why It Matters

Until a repository moves its pin, its hooks are not installed and its CI does not run the range checks, so a commit with no Change can still be made there.

## Context to Resume

Found during: Building Change trailers, 2026-12-15.

- The support: `guideline:changes-and-commits` § Merge Policy; a scaffolded engine already has the hooks.
- A repository's commits before the switch carry no trailer and are never rewritten once pushed; `engine-lint commits` reads only the ranges after it.
- `squash_merge_allowed` is set with each host's merge settings when the steward is initialized (`guideline:changes-and-commits` § Merge Policy; why: `decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on`); until that is built, the rollout sets it by hand.

## Intended Shape

For each public official repository, once this kernel merges, on its own branch and pull request: create the repository's first Change, move the kernel pin to a commit with this support, run `task install` so git uses `.githooks/commit-msg` and `.githooks/pre-push`, add the `commits` workflow from the scaffold's templates, and set `squash_merge_allowed` to match the host. Every commit of that pull request names the first Change.

In the steward's repository, on its own pull request: its initialization sets `squash_merge_allowed` in each repository's `.engine-lint.yaml` to match the host's merge settings. Trigger: the steward pins this kernel's support. Until then the rollout sets it by hand.
