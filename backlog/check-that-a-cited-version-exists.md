---
backlog_item_uuid: 837d7e5f-bf4c-486f-94af-c8fa96e6e38d
backlog_item_slug: check-that-a-cited-version-exists
title: "Check that a cited version exists, and say what a pending version cites while its text moves"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "The first record citing a pending version merges"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, document_title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# Check that a cited version exists, and say what a pending version cites while its text moves

## What

Lint checks that a version a document cites exists in the cited document's history, and the standards say what a pending version (`v{n}+{tag}`) cites while the cited text still moves.

## Why It Matters

A document can cite a version nobody made; a pending citation's meaning changes until its Change merges.

## Context to Resume

Raised with `decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model`: `written_by.agent_definition` cites a version, and the backfill cites `agent-definition:engine-lead` at a pending one.

## Intended Shape

A check reading the version index, and a rule in `guideline:versioning` § Citations.
