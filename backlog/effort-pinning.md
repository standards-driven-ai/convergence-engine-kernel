---
backlog_item_uuid: 01dd39ca-f45f-4d91-8377-6c19ebdf51bc
backlog_item_slug: effort-pinning
title: "Pin the reasoning effort a model runs at, beside the model"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
discovered_by: "The maintainer, after the 2026-12-09 launch merges"
trigger: "The maintainer rules on the rule that Opus 5.5 is pinned at medium effort"
concerns: [efficiency]
related_records:
  - {record_kind: guideline, record_uuid: 0c7ef84c-291d-4a36-84b5-82f3836fa0e9, record_title: "Model Pinning"}
  - {record_kind: decision, record_uuid: d517ab6a-f9d0-4432-97b9-66f1ae3e966a, record_title: "The consideration process is a kernel procedure, and models are pinned by discipline and capability grade"}
---

# Pin the reasoning effort a model runs at, beside the model

## What

Pin the reasoning effort each agent runs at, beside the model it runs on. The proposed first rule: Opus 5.5 (`claude-opus-5-5`) is pinned at medium effort. The rule is pending the maintainer's ruling and is not in force.

## Why It Matters

Model pins say which model runs a role, but not how hard it reasons, so the same pinned model can run at different cost and depth from one session to the next. A pinned effort makes runs comparable and their cost predictable.

## Context to Resume

- `guideline:model-pinning` holds the model pins: grades by discipline and harness, with the kernel's defaults in `model-grades.yaml`; `.engine-review.yaml` `agent_models` pins the review agents. Neither names an effort today, and no kernel tool sets one.
- Open: whether effort is pinned per model, per grade or per role; which harnesses can set it (`guideline:harness-support`); and what a run does where a harness cannot.

## Intended Shape

Once the maintainer rules, a Decision records the rule; `guideline:model-pinning` states where effort is pinned beside each model, and the files that pin models (`model-grades.yaml`, `agent_models`) carry it, rendered into each harness by `engine-harness install` where the harness supports it.
