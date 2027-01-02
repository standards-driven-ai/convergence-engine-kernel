---
backlog_item_uuid: 14760402-62d2-4727-8760-9328b0f4481a
backlog_item_slug: a-harness-writes-written-by
title: "A harness writes written_by into the document an agent creates"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "Claude Code gives a PostToolUse hook the agent and model of the call that created a record, on the machine that runs it; or the first live OpenCode run with a session map"
concerns: [change-control, sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: 9200f158-0251-4a0e-9206-8fda4b99ab6c, document_title: "A document names its harness, its effort, a delegate and a known model, or why what made it is not known"}
---

# A harness writes written_by into the document an agent creates

## What

The harness, not the session, writes the agent definition and model into `written_by`: in Claude Code a `PostToolUse` hook matched on the command that created a document, set in the person's or workspace's settings, rewriting the field in the file the command wrote; in OpenCode a plugin keeping a map from session to agent and model.

## Why It Matters

`ENGINE_AGENT_NAME` and `ENGINE_AGENT_MODEL` are set by the session, so every agent-form value is the agent's claim (`guideline:harness-support` § What Made a Document, The gap).

## Context to Resume

Deferred by `decision:2026-12-28-written-by-names-the-harness-a-delegate-and-a-known-model`. Rewriting the command in a `PreToolUse` hook is ruled out, since permission rules are evaluated against the rewritten command; a SessionStart hook knows only the session's starting model (both from Claude Code's hooks reference, as `guideline:harness-support` § What Made a Document cites it). Writing the field after the command, into the document, avoids both.

## Intended Shape

A hook or plugin shipped by `engine-harness install`, tests with fixtures of each harness's hook input, and the tools' refusals kept as the fallback where no hook runs.
