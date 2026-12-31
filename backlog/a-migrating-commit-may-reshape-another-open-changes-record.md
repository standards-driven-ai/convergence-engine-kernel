---
backlog_item_uuid: 077d8bb3-7cd3-49a7-9445-303ba052a088
backlog_item_slug: a-migrating-commit-may-reshape-another-open-changes-record
title: "A migrating commit may reshape another open Change's own record"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-31
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A second pull request shows a like share of commits failing lint on their own tree, about one in four, from a shape change split one record a commit"
concerns: [change-control]
cites_decisions:
  - {record_kind: decision, record_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, record_title: "A record's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint"}
---

# A migrating commit may reshape another open Change's own record

## What

A narrow exception to one commit naming one Change: a commit naming a migrating Change may also reshape another open Change's own record (never a record that Change covers), checked over the range that the difference is what the migration writes.

## Why It Matters

A shape change committed one record a commit leaves each other open Change record in the old shape until its own commit, so the trees between fail lint. Only a pull request's head must pass (`guideline:changes-and-commits` § Commits That Fail Lint on Their Own Tree), so this costs a clean search along a pull request's own commits, not correctness.

## Context to Resume

Found during: building `decision:2026-12-31-a-records-version-is-each-state-that-reaches-the-default-branch-and-only-merge-commits-land`.

- In the kernel's pull request #17, 72 of 296 commits failed lint on their own tree; 56 of them were in four runs where a shape change was split one record a commit. The exception removes at most those 56.
- Ruled: build it when a second pull request shows a like share.

## Intended Shape

1. The commit-msg hook accepts, under a migrating Change, a staged Change record of another open Change when the staged difference is only what the migration step writes.
2. A range check confirms each such difference by running the step over the record's earlier text.
3. Tests: an accepted reshape, a refused edit beyond the step's output, and a refused change to a record the other Change covers.
