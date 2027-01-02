---
backlog_item_uuid: c65921cc-96e7-4a8a-9f28-d33d09ee3920
backlog_item_slug: deferrals-need-a-named-block
title: "Deferrals need a named block"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-06
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The next question about why requested work was deferred, or a review finding of a deferral that names no block"
concerns: [session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: 0baed048-0768-4321-9a62-e7d455b096ac, document_title: "Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory"}
---

# Deferrals need a named block

## What

Requested work is still being deferred without a reason that blocks it. The intake-completeness guardrail already treats a deferral proposed only to avoid work an agent can finish in one round as a violation (`guardrail:intake-completeness`), but it runs at pull-request time, after the work was planned, briefed and reported, and the guidance agents read before acting carries no equivalent rule.

Defined target:

- **A brief carries the request whole.** Every brief a coordinating session writes lists each ask of the request verbatim, each with expected state `done`. A brief has no exit or slicing clause (stop after part, do a subset, leave the rest for later) unless the maintainer agreed to one.
- **A relay is reconciled before it is passed on.** Before relaying a subagent's report, the coordinator compares its "what's left" against the request, and either finishes the remaining work or asks the maintainer.
- **A stated need is a confirmed consumer.** When the maintainer says a consumer will need something, that counts as a confirmed consumer under YAGNI, not a hypothetical one.
- **A deferral names its block.** A recommendation to defer names what blocks the work: a ruling, an input, a tool or a rule. The cost or size of the work is never a block.
- **The rule reaches agents before they act.** The guardrail's one-round rule is extended into the guidance agents read before planning, once a guideline home exists for it (for example a kernel intake guideline).

## Why It Matters

Each unjustified deferral costs the maintainer a feedback round to find it, question it and restart the work, and some are never found. A deferral that names its block can be checked at once: either the block is real and the maintainer can lift it, or it is not and the work proceeds.

## Context to Resume

Found during: An audit of eight deferred asks across coordinated sessions, 2026-12-06.

- An audit of eight deferred asks found four causes: brief wording that permitted slicing or exiting early; YAGNI applied to needs the maintainer had stated; effort minimisation; and reports of "what's left" relayed without checking them against the request. Token pressure was possible but not shown in any case.
- Optional follow-up: run intake as a procedure whose asks are `for_each` items, so the stop guard refuses to end a session with an ask not `done` or agreed deferred. The experiment is framed, not run.
- Related: `decision:2026-12-03-agent-sessions-finish-work-now-in-parallel-and-keep-no-hidden-memory`.

## Intended Shape

A kernel intake guideline (backed by a Decision) states the five rules above; the coordinator's brief template, if one is written, carries the asks list with expected states; `guardrail:intake-completeness` cites the guideline and also flags a deferral that names no block.

Known gap meanwhile: the guardrail catches unjustified deferrals only at pull-request time.
