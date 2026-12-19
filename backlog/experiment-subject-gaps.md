---
backlog_item_uuid: 0aa6bfd3-8838-4021-b1b6-aab64fa279b6
backlog_item_slug: experiment-subject-gaps
title: "Gaps left in isolating an experiment's subjects"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-18
discovered_by: "Review battery on the experiment-subjects change, 2026-12-19"
trigger: "An engine needs its own subject definition; Claude Code reports a distinct agent type for workflow agents; OpenCode documents a per-agent way to leave out instruction files; or a subject runs on OpenCode"
concerns: [session-conduct]
related_records:
  - {record_kind: decision, record_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9, record_title: "An experiment's subjects receive only what the experiment gives them"}
---

# Gaps left in isolating an experiment's subjects

## What

What `decision:2026-12-18-an-experiments-subjects-receive-only-what-the-experiment-gives-them` leaves open:

- **Recognition by name.** The hooks recognize a subject only by the kernel's one definition name. An engine can't yet ship a subject definition of its own.
- **Untyped workflow agents.** A workflow agent started without a type was observed to report the same `workflow-subagent` type as every other untyped workflow agent (`guideline:harness-support` note 14). A subject is exempt only when its definition is named.
- **OpenCode, instruction files.** OpenCode loads project instructions into every agent, and its agents page names no per-agent field to leave them out (`guideline:harness-support` note 21).
- **OpenCode, the plugin.** OpenCode's plugin doesn't read which agent a child session runs as, so it holds a subject like any child session.
- **Hand edits in existing repositories.** An existing repository adds the two `experiment-subject.md` lines to its `.gitignore` by hand when it moves its kernel pin. No tool carries an edit to a scaffolded file the engine owns (see `backlog:kernel-pin-update`).

## Why It Matters

A Decision is not reopened by itself. Without this item, nothing watches for its revisit triggers. Until each gap closes, a subject started any other way still receives text from outside the experiment.

## Context to Resume

- The Decision's § Rationale ("When to revisit") and § Consequences.
- `guideline:harness-support` notes 14, 20 and 21.
- The rejected options are recorded in the Decision: exempting every `workflow-subagent`, a matcher in the hook settings, and a mark in the prompt.

## Intended Shape

- **A definition field.** The hooks recognize a subject by a field of its definition, such as an `experiment_subject: true` flag, rather than by the kernel's one name.
- **OpenCode support.**
  - The OpenCode plugin reads the child session's agent and leaves subjects alone.
  - `omits_instruction_files` is carried on OpenCode once it documents a way to leave instruction files out.
- **Ignore patterns.** Either one ignore pattern covers every shipped kernel definition, or the pin update rewrites the kernel-owned `.gitignore` lines.
