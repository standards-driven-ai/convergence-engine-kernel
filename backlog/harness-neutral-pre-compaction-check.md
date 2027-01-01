---
backlog_item_uuid: 323b2ec5-c8ab-4d1a-b51b-60d8b54b5932
backlog_item_slug: harness-neutral-pre-compaction-check
title: "A pre-compaction check that works in any harness"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "The steward engine's threads work, routed to the kernel through the steward"
trigger: "An engine besides the steward needs to act before compaction, or the steward runs in OpenCode"
concerns: [guardrails, session-conduct]
related_records:
  - {record_kind: guideline, record_uuid: 0041f62a-cb11-4c82-9264-885655a2f7d8, record_title: "Stop Guard"}
  - {record_kind: guideline, record_uuid: 7670a294-7ca8-4258-8759-7f0dbcb3c809, record_title: "Harness Support"}
---

# A pre-compaction check that works in any harness

## What

The kernel's stop guard asks an engine's conditions before a session stops, in every harness it supports (`guideline:stop-guard`, `guideline:harness-support`), but nothing in the kernel asks them before a conversation is compacted. The steward engine's threads guideline (`{record_kind: guideline, record_uuid: 76334630-c92a-4d2f-ba66-1330cb318b6c, record_title: "Threads: No Ask or Side Idea Is Lost"}` in `steward-convergence-engine`, § Before Compaction; not yet merged, so cited by identity alone) refuses a manual compaction while a thread is only noted through a Claude Code PreCompact hook of its own, and has nothing in OpenCode (`{record_kind: backlog_item, record_uuid: 8ad45c28-110a-48c3-bda0-8c2dc8135956, record_title: "Threads have no compaction hook in OpenCode"}` in `steward-convergence-engine`).

## Why It Matters

The known gap meanwhile: each engine that must act before compaction writes its own hook for each harness, and in OpenCode a steward session's noted threads can lose their context to compaction before they are recorded. They are not lost, since the request log holds them.

## Context to Resume

- Routed by the steward on request 01a27cc1-6a21-72aa-b14b-cdf3a0253245. The steward's own Decision on threads (`{record_kind: decision, record_uuid: 615545de-1635-4e89-a3e0-cb2f2edc7465, record_title: "A steward session notes every ask and side idea as a thread, and ends only once each is recorded"}` in `steward-convergence-engine`) names a harness-neutral kernel check as what would replace its hook.
- Constraints already weighed there: an automatic compaction is never refused, since in Claude Code it can be the recovery at the context limit (Hooks reference, Anthropic, https://code.claude.com/docs/en/hooks § PreCompact, read 2026-12-15 by the steward session that drafted its Decision; TODO(verify) here); a manual one is refused once, then allowed. Beyond refusing, the hook only shapes the summary (the same Hooks reference § PreCompact; TODO(verify) here).
- The kernel's reading of OpenCode, recorded in `guideline:stop-guard` § Compaction, whose source is `guideline:harness-support` note 2 (OpenCode v2.4.4): the current plugin interface's `compaction` hook only shapes the summary, and `experimental.session.compacting` belongs to the earlier interface. Whether OpenCode can refuse a compaction at all is open. TODO(verify) against OpenCode's source.

## Intended Shape

**Defined target:** `engine-stop-guard` gains a pre-compaction entry point, with a hook adapter per harness beside the Stop adapters (`src/convergence_engine_kernel/stop_guard/adapters.py`). It asks the same conditions as a stop, refuses a manual compaction once while any condition owes work and never refuses an automatic one, and otherwise adds a condition's summary instructions to the compaction summary. Engines declare those instructions with their conditions in `.engine-stop-guard.yaml`. `engine-harness install` installs the hooks. In a harness that cannot refuse, it only shapes the summary, and `guideline:harness-support` says so. The steward then drops its own hook.
