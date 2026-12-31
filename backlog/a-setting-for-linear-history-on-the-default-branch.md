---
backlog_item_uuid: 84374f5e-cddc-486d-bb34-de125817eba0
backlog_item_slug: a-setting-for-linear-history-on-the-default-branch
title: "A setting, with support, for linear history on the default branch"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-31
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A repository needs pull requests to land by rebase or fast-forward, so its default branch keeps a linear history"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint"}
---

# A setting, with support, for linear history on the default branch

## What

A setting, off by default and named for what it allows, under which a pull request may land on the default branch by rebase merge or fast-forward, with the support that makes versions, citations and checks hold there.

## Why It Matters

Today only a merge commit lands a pull request, and the landing check refuses a rebase merge, a fast-forward or a direct push (`CHANGE_LANDED_BY_MERGE`; `guideline:changes-and-commits` § Merge Policy). A group that keeps a linear history cannot adopt the engines until the setting exists.

## Context to Resume

Found during: building the version count of `decision:2026-12-31-a-documents-version-is-each-state-that-reaches-the-default-branch-and-only-merge-commits-land`.

- Under a linear landing every commit of a pull request reaches the first-parent line, so each makes a version of each document it changes, and a version can hold part of a Change's work. The count stays true, a state per commit; what changes is how many versions a merged pull request makes.
- In the kernel's pull request #17, 72 of 296 commits failed lint on their own tree; each would sit on the line, so a fault searched along it meets failing trees (`guideline:changes-and-commits` § Commits That Fail Lint on Their Own Tree).

## Intended Shape

1. A key in `registry:configuration-keys`, off by default, that lets the landing check accept a rebase merge and a fast-forward; a direct push stays refused.
2. A pending citation names the last version its Change's commits made, which the index already gives (`guideline:versioning` § Citations).
3. The friction-disclosure notice (`guideline:configuration`), given where the setting is turned on: "Linear history is on: each commit of a pull request becomes a version of every document it changes, and a commit that fails lint on its own tree sits on the default branch, where a fault is searched."
4. Tests of the count, the pending rewrite and the landing check under each landing the setting allows.
