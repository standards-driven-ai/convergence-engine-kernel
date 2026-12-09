---
backlog_item_uuid: bc4b2234-bff5-45cf-8537-1f7d94d529a0
backlog_item_slug: model-and-harness-support
title: "Support for models and harnesses from other providers: realizations per harness, and engines that state the models they were tested with"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
discovered_by: "Planning, 2026-11-25"
trigger: "The open-source release, or the first test of another model or harness"
concerns: [guardrails, repository-structure]
related_records:
  - {record_kind: decision, record_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, record_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Support for models and harnesses from other providers: realizations per harness, and engines that state the models they were tested with

## What

- Define an engine's guidance and agent definitions once, in a general way, with a realization per supported model or harness. Claude Code and OpenCode are the first two.
- Each engine version states the models it was tested with and the models it supports. An engine is installed for the models a member wants to use; using a model not listed as tested shows a warning that the engine may not perform as expected.
- Accept a model for a kind of work only if it passes that work's sample cases.

## Why It Matters

More people can test and use convergence engines if the engines are not tied to one provider. A stated test record tells a member what to expect before they rely on an untested model.

## Context to Resume

- Support for non-Anthropic models belongs in the backlog so that more people can test and work with convergence engines. Sidecar realization, whatever it comes to be named, is the approach for generalizing a convergence engine to any type of model, and an engine version defines the models it has been tested with and the models it supports.
- The name for "sidecar realization" still needs a naming pass.
- Built: the stop guard's harness support matrix and the agents-and-skills rendering per harness (`guideline:harness-support`).
