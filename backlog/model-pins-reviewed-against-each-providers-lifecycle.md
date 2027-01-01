---
backlog_item_uuid: 44ffa366-dff3-4585-acd6-35799c6e24e2
backlog_item_slug: model-pins-reviewed-against-each-providers-lifecycle
title: "Model pins are reviewed against each provider's model lifecycle"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-29
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A pinned or known model is deprecated by its provider, or a provider announces a retirement date for one"
concerns: [change-control]
cites_guidelines:
  - {document_kind: guideline, document_uuid: 0c7ef84c-291d-4a36-84b5-82f3836fa0e9, document_title: "Model Pinning"}
---

# Model pins are reviewed against each provider's model lifecycle

## What

A review that checks every model the kernel pins or knows (`guideline:model-pinning`, `known-models.yaml`) against its provider's published lifecycle, and reports a pinned model that is deprecated or has a retirement date, with the provider's recommended replacement. The kernel has no such review today: a pin stays until someone notices its model is gone.

## Why It Matters

Providers retire models on a schedule. Once a model is retired, requests to it fail, so a session pinned to it stops working, and a replacement model needs a recorded run before it counts as tested in an official repository. Noticing early leaves time to test the replacement.

## Context to Resume

Found during: the request for full Change support (request 01a27cc1), when the maintainer's rulings asked for this as a backlog item.

- Anthropic describes four lifecycle states (active, legacy, deprecated, retired), lists each model's state and tentative retirement date, gives at least 60 days' notice before retiring a publicly released model, and returns a 404 for a retired model on the Claude API; partner-operated platforms set their own schedules (Claude Platform docs, "Model deprecations", § Overview, § Notifications and § Model status, https://platform.claude.com/docs/en/about-claude/model-deprecations, read 2026-12-29).
- OpenAI calls a model deprecated once its retirement is announced and shut down after its shutdown date, with at least six months' notice for generally available models, three for specialised variants, and as little as two weeks for preview models (OpenAI API docs, "Deprecations", https://developers.openai.com/api/docs/deprecations, read 2026-12-29).
- Whether the other providers a harness can reach (OpenCode's defaults, OpenRouter) publish lifecycle schedules, and which pages to read, is part of the work.
- Related: the formal model evaluation process the maintainer asked for (round 9, RB-1), which a replacement model would go through.

## Intended Shape

1. The review reads each provider's lifecycle source for every pinned and known model and reports its state, any retirement date and the recommended replacement.
2. It runs on a schedule and before a kernel release, and a pin to a deprecated model is reported as a finding with its retirement date.
3. Where a provider publishes no machine-readable lifecycle, the review says so rather than reporting the model as current.
