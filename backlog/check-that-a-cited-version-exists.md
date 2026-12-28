---
backlog_item_uuid: 837d7e5f-bf4c-486f-94af-c8fa96e6e38d
backlog_item_slug: check-that-a-cited-version-exists
title: "Check that a cited version exists, and say what a pending version cites while its text moves"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "The first record citing a pending version merges"
concerns: [change-control]
cites_decisions:
  - {record_kind: decision, record_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, record_title: "A record names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# Check that a cited version exists, and say what a pending version cites while its text moves

## What

Lint checks that a version a record cites exists in the cited record's history, and the standards say what a pending version (`v{n}+{tag}`) cites while the cited text still moves.

## Why It Matters

A record can cite a version nobody made; a pending citation's meaning changes until its Change merges.

## Context to Resume

Raised with `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model`: `recorded_by.agent_definition` cites a version, and the backfill cites `agent-definition:engine-lead` at a pending one.

## Intended Shape

A check reading the version index, and a rule in `guideline:versioning` § Citations.
