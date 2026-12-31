---
backlog_item_uuid: ea972498-635c-49e0-82f8-3ce64d67813d
backlog_item_slug: forbidden-strings-in-unchanged-lines
title: "Forbidden strings in the unchanged lines of a changed document"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-02
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "on-request"
concerns: [privacy, guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Forbidden strings in the unchanged lines of a changed document

## What

The review context matches forbidden strings only in added lines and changed paths (`review/forbidden.py`), so a name already in a changed document's unchanged lines, or in a renamed file's unchanged lines, is never listed.

## Why It Matters

A document the change touches is published again with it; a forbidden string it already held passes the privacy guardrail unseen unless a reviewer happens to read the whole file.

## Context to Resume

Found during: A review battery whose scoped privacy re-run found matches the review context had not listed.

A battery's scoped privacy re-run found four matches in the unchanged lines of a renamed Decision that the review context had not listed; they were fixed by hand. Options: scan every line of each changed file and mark which matches are pre-existing; or scan the whole tree on request.

## Intended Shape

Every line of a changed file scanned, each match labelled added or pre-existing, both listed by number in § Forbidden Strings.
