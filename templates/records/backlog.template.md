---
backlog_item_uuid: $backlog_item_uuid
backlog_item_slug: $backlog_item_slug
title: $title_yaml
record_schema_version: 2
scope: repository
backlog_item_status: open
categories: $categories_yaml
discovered_on: $discovered_on
discovered_by: $discovered_by_yaml
trigger: $trigger_yaml
concerns: $concerns_yaml
$cites_lines
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# discovered_by_record: {record_kind: <kind>, record_uuid: <…>, record_title: "<…>"}   the record whose work found it, in place of discovered_by
# Each record it cites, at least one, in the field named for the cited kind; `engine-record new backlog --cites <UUID>` writes them:
# cites_decisions: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   Decisions it rests on or would change
# cites_backlog_items: [{record_kind: backlog_item, record_uuid: <…>, record_title: "<…>"}]   other backlog items it depends on or follows
# cites_guidelines: [{record_kind: guideline, record_uuid: <…>, record_title: "<…>"}]   guidelines it concerns
# cites_patterns: [{record_kind: pattern, record_uuid: <…>, record_title: "<…>"}]   patterns it concerns
# cites_guardrails: [{record_kind: guardrail, record_uuid: <…>, record_title: "<…>"}]   guardrails it concerns
# cites_registries: [{record_kind: registry, record_uuid: <…>, record_title: "<…>"}]   registries it concerns
# related_paths: [docs/some-file.md]   repository paths the item concerns
---

# $title

## What

{The idea, improvement, gap or debt.}

## Why It Matters

{What it costs to leave it, or what it makes possible.}

## Context to Resume

{Where it came from (a resolvable reference), options already considered, constraints, open questions.}

## Intended Shape

{What done would look like, as far as known.}
