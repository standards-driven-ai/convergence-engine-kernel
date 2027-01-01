---
backlog_item_uuid: 2dc462de-1430-4aab-bb58-8e0d7867cea8
backlog_item_slug: harness-session-to-engine-sessions
title: "A harness session finds the engine sessions it runs"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "The steward engine's threads work, routed to the kernel through the steward"
trigger: "The steward's threads need it after compaction in a harness with no restoring hook, or a second engine needs the link"
concerns: [session-conduct]
related_records:
  - {record_kind: guideline, record_uuid: 0041f62a-cb11-4c82-9264-885655a2f7d8, record_title: "Stop Guard"}
  - {record_kind: guideline, record_uuid: 7670a294-7ca8-4258-8759-7f0dbcb3c809, record_title: "Harness Support"}
---

# A harness session finds the engine sessions it runs

## What

A harness gives each session its own ID: Claude Code's `$CLAUDE_CODE_SESSION_ID` (Environment variables, Anthropic, https://code.claude.com/docs/en/env-vars, read 2026-12-05, as `guideline:stop-guard` § Compaction records), and OpenCode's `$OPENCODE_SESSION_ID` (OpenCode's source at v2.4.4, anomalyco/opencode, https://github.com/anomalyco/opencode/blob/v2.4.4/packages/core/src/tool/plugin/shell.ts, read 2026-12-05, as `guideline:harness-support` note 15 records), and the steward engine mints its own steward session UUID, never the harness's ID, and starts engine sessions under it (`{record_kind: pattern, record_uuid: 58dfa313-3e40-4e9b-b912-82c62f92f1da, record_title: "The steward-route Commands"}` in `steward-convergence-engine`, § Global Flags, as changed on a branch not yet merged, so cited by identity alone). Nothing in the kernel records which engine sessions a harness session runs, so after compaction a session can find its harness ID but not the sessions it was running.

## Why It Matters

The known gap meanwhile: the steward's threads restore a session's steward session UUIDs after compaction through a Claude Code SessionStart hook of its own (`{record_kind: guideline, record_uuid: 76334630-c92a-4d2f-ba66-1330cb318b6c, record_title: "Threads: No Ask or Side Idea Is Lost"}` in `steward-convergence-engine`, § Before Compaction). In OpenCode a compacted steward session may not know its own `--session-uuid` (`{record_kind: backlog_item, record_uuid: 8ad45c28-110a-48c3-bda0-8c2dc8135956, record_title: "Threads have no compaction hook in OpenCode"}` in `steward-convergence-engine`), and each engine that starts sessions would write the link again.

## Context to Resume

- Routed by the steward on request 01a27cc1-6a21-72aa-b14b-cdf3a0253245, as a need of the steward's threads ledger.
- The stop guard already keys per-session files by a hash of the harness session ID, git-ignored (`guideline:stop-guard` § What the Guard Remembers), and compaction keeps the harness ID in both harnesses: Claude Code names `/clear` and resuming, not compaction, as what changes it (https://code.claude.com/docs/en/env-vars, read 2026-12-05), and OpenCode compacts a session in place under the same ID (`guideline:harness-support` note 2: OpenCode v2.4.4, `packages/core/src/session/compaction.ts`, read 2026-12-05). A link keyed the same way would survive compaction.
- Open: whether the link is committed or local only; and whether it belongs in the stop guard's store or a store of its own.

## Intended Shape

**Defined target:** a kernel helper, with a command, that records "harness session H runs engine session S" when an engine mints or starts S, and lists the engine sessions of the current harness session, read from `$CLAUDE_CODE_SESSION_ID` or `$OPENCODE_SESSION_ID`. It is git-ignored local state, like the stop guard's. The steward's ledger and its restoring hook read it, in any harness.
