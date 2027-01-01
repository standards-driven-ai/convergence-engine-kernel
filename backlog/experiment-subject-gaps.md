---
backlog_item_uuid: 0aa6bfd3-8838-4021-b1b6-aab64fa279b6
backlog_item_slug: experiment-subject-gaps
title: "Gaps left in isolating an experiment's subjects"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-18
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "An engine needs its own subject definition; Claude Code reports a distinct agent type for workflow agents; OpenCode documents a per-agent way to leave out instruction files; or a subject runs on OpenCode"
concerns: [session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9, document_title: "An experiment's subjects receive only what the experiment gives them"}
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

Found during: Review battery on the experiment-subjects change, 2026-12-19.

- The Decision's § Rationale ("When to revisit") and § Consequences.
- `guideline:harness-support` notes 14, 20 and 21.
- The rejected options are recorded in the Decision: exempting every `workflow-subagent`, a matcher in the hook settings, and a mark in the prompt.

## Intended Shape

- **A definition field.** The hooks recognize a subject by a field of its definition, such as an `experiment_subject: true` flag, rather than by the kernel's one name.
- **OpenCode support.**
  - The OpenCode plugin reads the child session's agent and leaves subjects alone.
  - `omits_instruction_files` is carried on OpenCode once it documents a way to leave instruction files out.
- **Ignore patterns.** Either one ignore pattern covers every shipped kernel definition, or the pin update rewrites the kernel-owned `.gitignore` lines.
