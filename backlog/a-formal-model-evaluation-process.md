---
backlog_item_uuid: 4da18f41-8e2a-480f-8787-9d4b4875dfe0
backlog_item_slug: a-formal-model-evaluation-process
title: "A formal process for evaluating a model before it counts as tested"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-29
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A model is to be added to the pins, or a run for evaluation is planned"
concerns: [session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, document_title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 0c7ef84c-291d-4a36-84b5-82f3836fa0e9, document_title: "Model Pinning"}
---

# A formal process for evaluating a model before it counts as tested

## What

A defined evaluation a model runs before it counts as tested: the tasks it runs, what it is compared against, what result admits it, and the record that keeps the outcome.

## Why It Matters

Today a model becomes tested by a run for evaluation on a branch that gives it `tested_since`, and who judges the run, on what work and by what bar, is decided each time. Adding a model is ad hoc until this exists, and grades between models (`guideline:model-pinning` § The Kernel's Defaults) stay unmeasured.

## Context to Resume

Recorded under `decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model` rule 5, which lets an untested known model run for evaluation. The models first in line are Kimi K3.1 Pro, OpenCode's default pin, and GLM-5.4, the second blind reader there, both untested. `guideline:consideration` already runs experiments and may hold the comparison method.

## Intended Shape

A kernel procedure (`guideline:consideration` style) that runs a model over a fixed set of tasks against a tested model, records the result, and, when it passes, lands `tested_since` with the run's records; once it exists, model-pinning names it as the way a model becomes tested.
