---
backlog_item_uuid: b0a2d6a9-f94d-46ee-8d01-fe99d36b94ab
backlog_item_slug: blind-readers-on-other-harnesses
title: "Decide how blind readers run headless on harnesses other than Claude Code"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
discovered_by: "Planning, 2026-12-08"
trigger: "Before the battery is first run through OpenCode, or when another harness is added"
concerns: [guardrails]
related_records:
  - {record_kind: decision, record_uuid: b499ba2b-011d-4832-8c2a-deb83085e136, record_title: "The two blind readers run on Haiku and Sonnet, and may run headless"}
---

# Decide how blind readers run headless on harnesses other than Claude Code

## What

`decision:2026-11-27-the-blind-readers-run-on-haiku-and-sonnet` lets a session run each blind reader headless, given only its task file. In Claude Code that is `claude -p` with the reader's pinned model. How a reader runs headless on OpenCode (`opencode run` or its server API), and on any harness added later, is not settled: which command, how the reader's pinned model is passed, how its answer is saved where the launch line says, and what the reader can read besides its task file.

## Why It Matters

Until it is settled, a session on another harness runs the readers as subagents, whose blindness rests on what that harness hands a subagent rather than on what the reader is given.

## Context to Resume

- `guideline:review-battery` § Session Agents states the exception; `guideline:harness-support` notes 12 and 13 state it per harness.
- A headless reader must still be blind: no repository instructions file, no session history, only the diff and its one line of instruction.

## Intended Shape

Per harness, the command and options that run a reader headless on its pinned model with only its task file, verified live, recorded in `guideline:harness-support`; and, if useful, a launch line from `engine-review explain-back` that names the command.
