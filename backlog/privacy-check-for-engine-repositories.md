---
backlog_item_uuid: 6f8adcee-bd6b-4530-baf4-62f524a4183b
backlog_item_slug: privacy-check-for-engine-repositories
title: "A privacy check for engine repositories that fails closed"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
discovered_by: "The kernel's early planning"
trigger: "Before an engine records anything about a person other than the member it serves, or before the first public release"
concerns: [privacy, guardrails]
related_records:
  - {record_kind: decision, record_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, record_title: "Engines are generated from one scaffold that pins the kernel"}
---

# A privacy check for engine repositories that fails closed

## What

A lint check that refuses a commit carrying personal data into an engine or kernel repository, and refuses the commit when it cannot run, rather than skipping.

## Why It Matters

Engine repositories are meant to be released publicly. One engine's privacy check skips with a notice when no workspace resolves, and a skipped check reads as a pass.

## Context to Resume

One unknown: how its terms cover other people's circumstances without becoming personal content themselves. That engine's check reads its terms from a workspace's personal details, which engine repositories never have, so it was left out of the scaffold. Until then the agent guide forbids personal data, and the forbidden-terms check covers ruled-out words. The pre-commit and pre-push hooks now refuse a forbidden string from the git-ignored local list, and refuse when the list cannot be read (`guideline:review-battery` § Forbidden Strings in the Hooks); what remains is terms read from a named workspace, and failing closed when none is named rather than passing an empty list.

## Intended Shape

The check reads its terms from a private workspace the maintainer names, holds none itself, and fails closed when none is named.
