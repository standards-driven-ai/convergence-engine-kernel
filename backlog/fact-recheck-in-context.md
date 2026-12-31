---
backlog_item_uuid: ae939c9a-79db-4bda-b0b5-c20fe3c17b43
backlog_item_slug: fact-recheck-in-context
title: "The context tool shows a fact that is due for its recheck"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "When the first fact is written in any repository"
concerns: [sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: 5e81eaa2-4426-47e3-ad72-618b3b76317f, document_title: "A fact is concluded from sources, kept apart from them, and rechecked"}
---

# The context tool shows a fact that is due for its recheck

## What

When `engine-context-retrieval` gives a fact whose `recheck_on` has passed, it says so beside the fact, with its `recheck_when` where one is given, so the session rechecks the fact before relying on it. The day is the reader's today, computed at read time and never stored.

## Why It Matters

A fact's recheck point is only useful if someone sees it pass. Lint cannot report it, since no lint result depends on today's date, so the reader that gives the fact to a session is where staleness becomes visible.

## Context to Resume

Found during: Adding the fact kind to the kernel.

- The kind and why staleness is computed: `decision:2026-12-08-a-fact-is-concluded-from-sources-and-kept-apart-from-them`.
- The fields: `artifact-types/registry.md` § Fact.
