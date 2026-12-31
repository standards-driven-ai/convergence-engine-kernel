---
backlog_item_uuid: b0a2d6a9-f94d-46ee-8d01-fe99d36b94ab
backlog_item_slug: blind-readers-on-other-harnesses
title: "Run the blind readers headless on their pinned OpenCode models, and on harnesses added later"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A provider for the readers' pinned OpenCode models is configured, or another harness is added"
concerns: [guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: b499ba2b-011d-4832-8c2a-deb83085e136, document_title: "The two blind readers run on two different pinned models, and may run headless"}
---

# Run the blind readers headless on their pinned OpenCode models, and on harnesses added later

## What

The OpenCode command is settled and verified live on stand-in models (`guideline:harness-support` note 13), and `engine-review explain-back` prints it as a `headless` line. Left open:

- Run it on the readers' pinned OpenCode models (`moonshotai/kimi-k3.1-pro` for reader A, `zhipuai/glm-5.4` for reader B), once a provider for each is configured (`backlog:model-and-harness-support` § Context to Resume).
- Keep a member's global `~/.config/opencode/AGENTS.md` from the reader: `OPENCODE_DISABLE_PROJECT_CONFIG` keeps it, so it would reach the reader. Test whether `OPENCODE_CONFIG_CONTENT` or another documented switch drops it.
- The command for each harness added later (Gemini CLI, Codex).

## Why It Matters

A reader is blind only if nothing but its task reaches it; a member's global instructions would break that, and the stand-in models say nothing about how the pinned ones read a diff.

## Context to Resume

Found during: Planning, 2026-12-08.

- `guideline:review-battery` § Session Agents; `guideline:harness-support` notes 12 and 13.
- The test that showed what reaches a reader: a canary instruction ("begin every answer with the word …") in each instruction file, and a synthetic diff in `.claude/guard-reports/`, so nothing of the repository goes to a model.

## Intended Shape

Note 13's gaps closed and the OpenCode cell `supported`; a note and a `headless` line per further harness.
