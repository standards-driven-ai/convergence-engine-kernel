---
backlog_item_uuid: 60be4004-9b68-4101-9eb3-1f2a5e00483b
backlog_item_slug: hybrid-external-claims-reads-the-pull-request-description
title: "The hybrid external-claims guardrail reads the pull request description"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-31
discovered_by: "The review battery on the verify-before-stating change, 2026-12-31"
trigger: "A battery runs external-claims in hybrid mode as its default, or a hybrid run lets an uncited claim in a description through"
concerns: [guardrails, sourcing]
related_records:
  - {record_kind: decision, record_uuid: 3bc03dca-5a54-426f-ac12-1745e4bc9712, record_title: "Agents verify every claim before stating it, in everything they say, and mark what they cannot verify"}
  - {record_kind: guardrail, record_uuid: 0189afda-56fe-4d34-86bd-2bd880878ca9, record_title: "External Claims"}
---

# The hybrid external-claims guardrail reads the pull request description

## What

When `guardrail:external-claims` runs in its hybrid form, it reviews only the lines the change adds, never the pull request description, so in a `hybrid` run the description goes unchecked; only the guardrail's agent reads it (`guardrail:external-claims` § Checklist, What is reviewed).

## Why It Matters

The pull request description is the statement most often read and acted on (`decision:2026-12-09-agents-verify-every-claim-before-stating-it` § Options Considered). A repository whose default mode is `hybrid` would let an uncited outside claim in a description through, with no finding to say it was not checked.

## Context to Resume

- The Decision scoped this out: its § Consequences says the hybrid form still reads the diff only. The review battery on that change (branch `kernel/verify-before-reporting`, 2026-12-31) found no record tracking it.
- The plumbing exists: `engine-review run-hybrid` takes `--description`, and `GuardrailContext.description` carries it to hybrid guardrails (`src/convergence_engine_kernel/review/hybrid/guardrails.py`); `src/convergence_engine_kernel/review/hybrid/hidden_choice.py` already reads it. `src/convergence_engine_kernel/review/hybrid/external_claims.py` builds its subjects from the changed files' added lines alone.
- Open question: whether the description's sentences go through the same probes as added prose, and whether the description's own mark (stating a claim is unverified, what would verify it, and that nothing rests on it) needs its own probe.

## Intended Shape

The hybrid external-claims guardrail plans the description's sentences as subjects beside the added lines, with tests for a description carrying an uncited outside claim and one carrying a marked claim, and the guardrail's checklist drops its "when the guardrail runs as its agent" limit.
