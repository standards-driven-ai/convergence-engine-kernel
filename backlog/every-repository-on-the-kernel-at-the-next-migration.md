---
backlog_item_uuid: 11cb4818-eecb-457d-8616-4f16453fa345
backlog_item_slug: every-repository-on-the-kernel-at-the-next-migration
title: "Every repository on the kernel, with its hooks, lint, Change trailers and forbidden-string check, at the next kernel migration"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-16
discovered_by: "Kernel review of which repositories run the kernel's checks"
trigger: "The next kernel migration, when repositories next move their kernel pin"
concerns: [change-control, privacy]
related_records:
  - {record_kind: backlog_item, record_uuid: 3da42025-4b58-4100-b6a5-3540106c5562, record_title: "Moving an engine to a newer kernel commit"}
  - {record_kind: decision, record_uuid: 0e5325ca-88de-419e-8e63-8e2b45121dc3, record_title: "The pre-commit and pre-push hooks refuse a forbidden string a commit or a push adds"}
  - {record_kind: decision, record_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, record_title: "Engines are generated from one scaffold that pins the kernel"}
---

# Every repository on the kernel, with its hooks, lint, Change trailers and forbidden-string check, at the next kernel migration

## What

At the next kernel migration, bring every repository the project keeps onto the kernel, so each runs the same checks: the pre-commit and pre-push hooks, lint, Change trailers and the forbidden-string check. That covers the repositories already on the kernel and the kinds that are not today: the project's website, the organization's `.github` repository, the releases repository, workspaces, and any engine not yet on the kernel.

## Why It Matters

A repository receives the kernel's checks only when it pins the kernel and refreshes its scaffold files. Today the engines on the kernel have a pre-commit hook but none yet has the pre-push hook, and the other kinds have no hooks, no lint configuration and no forbidden-string check at all, though some of them are public, or will be, and carry the same risk of a private name or an uncited claim reaching their history. Each check added to the kernel widens that gap until the next migration closes it.

## Context to Resume

- The checks: `guideline:review-battery` § Forbidden Strings in the Hooks (why: `decision:2026-12-16-the-hooks-refuse-a-forbidden-string-a-commit-or-push-adds`); lint, `engine-lint` configured by `.engine-lint.yaml` (`registry:configuration-keys`); Change trailers, the backlog item "Changes required in every repository" (`708df53b-36c5-486a-bbaf-9c69d9425f5a`), not yet merged, which brings each public official repository onto Change support when it moves its pin. This item extends that rollout to every kind of repository and to every kernel check.
- How a pin moves and what it refreshes: `backlog:kernel-pin-update`.
- The checks run through `uv run --frozen` from a `pyproject.toml` that pins the kernel, and the forbidden-string check reads `.engine-review.yaml`. A repository with no Python project, such as a website or an organization's `.github` repository, needs both added; the standards repository is the precedent of a repository that is not an engine and still runs the kernel's tools.
- Open questions: which checks fit a repository that holds no records (lint's record checks have nothing to read there, while the hooks and the forbidden-string check do); and whether a workspace takes the same scaffold files or a smaller set.

## Intended Shape

For each repository, on its own branch and pull request in that repository, during the next kernel migration: pin the kernel at the migration's commit; add or refresh `.githooks/` (pre-commit, pre-push), `.engine-lint.yaml`, `.engine-review.yaml` and the CI workflow from the scaffold's templates, leaving out lint's record checks where the repository holds no records; run `task install` so git uses the hooks; record the repository's first Change. A list of every repository and the checks each runs, kept where the migration is planned, shows which are done.
