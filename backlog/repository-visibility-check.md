---
backlog_item_uuid: 134d61e2-ed4b-40f6-af6c-440a4a7d8f29
backlog_item_slug: repository-visibility-check
title: "A check that each repository is still private until its release"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
discovered_by: "The kernel's early planning"
trigger: "Before the first engine holds content that must not be public"
concerns: [privacy, guardrails]
related_records:
  - {record_kind: decision, record_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, record_title: "Engines are generated from one scaffold that pins the kernel"}
---

# A check that each repository is still private until its release

## What

A check that each engine repository is private on its host until it is released.

## Why It Matters

The repositories hold working records not yet rewritten for release; a repository made public early publishes them.

## Context to Resume

It needs a call to the host, which the pre-commit lint does not make, so it was left out of the scaffold.

## Intended Shape

A task that asks the host for each repository's visibility and fails on a public one, run at session start or by the steward.
