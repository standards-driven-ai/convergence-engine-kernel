---
backlog_item_uuid: ea972498-635c-49e0-82f8-3ce64d67813d
backlog_item_slug: forbidden-strings-in-unchanged-lines
title: "Forbidden strings in the unchanged lines of a changed record"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-02
trigger: "on-request"
concerns: [privacy, guardrails]
cites_decisions:
  - {record_kind: decision, record_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, record_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Forbidden strings in the unchanged lines of a changed record

## What

The review context matches forbidden strings only in added lines and changed paths (`review/forbidden.py`), so a name already in a changed record's unchanged lines, or in a renamed file's unchanged lines, is never listed.

## Why It Matters

A record the change touches is published again with it; a forbidden string it already held passes the privacy guardrail unseen unless a reviewer happens to read the whole file.

## Context to Resume

Found during: A review battery whose scoped privacy re-run found matches the review context had not listed.

A battery's scoped privacy re-run found four matches in the unchanged lines of a renamed Decision that the review context had not listed; they were fixed by hand. Options: scan every line of each changed file and mark which matches are pre-existing; or scan the whole tree on request.

## Intended Shape

Every line of a changed file scanned, each match labelled added or pre-existing, both listed by number in § Forbidden Strings.
