---
backlog_item_uuid: 422fb37a-a525-4ea3-9ba7-d8a62878c20e
backlog_item_slug: standard-form-asks-the-kind-boundaries
title: "The standard-form guardrail asks the kind boundaries"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-09
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "the kernel/facets branch, which also changes guardrail:standard-form, has merged; or a converted guideline is found holding a checklist, a per-value table or a decision table out of form"
concerns: [guardrails, documentation]
cites_decisions:
  - {record_kind: decision, record_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97, record_title: "A record's kind is chosen by a stated test, and a checklist is a kind of its own"}
---

# The standard-form guardrail asks the kind boundaries

## What

`guardrail:standard-form` asks only whether a changed guideline guides and a changed pattern states a shape. It does not yet ask the rest of `guideline:writing-records` § Choosing a Record's Kind: whether a changed guideline holds a checklist, a per-value table that belongs in a registry, a step list that is a `repeatable-procedure` pattern, or a choice settled by conditions that is not in the decision-table form; whether a changed checklist asks only closed questions of one subject at one point; and whether a `project-layout` pattern restates a file's content.

## Why It Matters

Without the question in review, a guideline split by § Choosing a Record's Kind can keep a checklist or a registry table inside it and nothing reports it, and two authors file the same content differently.

## Context to Resume

Found during: settling the record-kind boundaries.

The boundaries: `decision:2026-12-09-record-kinds-are-chosen-by-a-stated-test`. The open change on branch `kernel/facets` also edits `guardrails/standard-form.md`, adding a question about facets in a standard module's core, so this waits for it to merge rather than make a conflicting edit. The hybrid form (`src/convergence_engine_kernel/review/hybrid/standard_form.py`) asks one closed question per changed guideline and pattern; checklists would need a question of their own.

## Intended Shape

The guardrail's question and checklist name every row of the decision table that a guideline section can meet; checklists join the kinds it reviews, with a closed question of their own in the hybrid form; fixtures for a guideline holding a checklist, a per-value table and a decision table out of form. Then `task review -- write-reviewers` and `task harness -- install`.
