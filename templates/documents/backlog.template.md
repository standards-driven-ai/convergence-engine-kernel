---
backlog_item_uuid: $backlog_item_uuid
backlog_item_slug: $backlog_item_slug
title: $title_yaml
document_schema_version: 6
scope: $scope
backlog_item_status: open
categories: $categories_yaml
discovered_on: $discovered_on
written_by: $written_by
trigger: $trigger_yaml
concerns: $concerns_yaml
$cites_lines
# Template guidance, never copied into a document: engine-document drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the document uses it.
# discovered_by_document: {document_kind: <kind>, document_uuid: <…>, document_title: "<…>"}   the document whose work found it
# Each document it cites, at least one, in the field named for the cited kind; `engine-document new backlog --cites <UUID>` writes them:
# cites_decisions: [{document_kind: decision, document_uuid: <…>, document_title: "<…>"}]   Decisions it rests on or would change
# cites_backlog_items: [{document_kind: backlog_item, document_uuid: <…>, document_title: "<…>"}]   other backlog items it depends on or follows
# cites_guidelines: [{document_kind: guideline, document_uuid: <…>, document_title: "<…>"}]   guidelines it concerns
# cites_patterns: [{document_kind: pattern, document_uuid: <…>, document_title: "<…>"}]   patterns it concerns
# cites_guardrails: [{document_kind: guardrail, document_uuid: <…>, document_title: "<…>"}]   guardrails it concerns
# cites_registries: [{document_kind: registry, document_uuid: <…>, document_title: "<…>"}]   registries it concerns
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
