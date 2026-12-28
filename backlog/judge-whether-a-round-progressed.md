---
backlog_item_uuid: f92939ae-add9-403d-ac80-9f4bc9a407bd
backlog_item_slug: judge-whether-a-round-progressed
title: "Judge whether a convergence round progressed, and raise a missed approach as a challenge"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-11-25
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "Stall detection is built (the stall rule in the spend and fast-mode Decision)"
concerns: [efficiency, guardrails]
cites_decisions:
  - {record_kind: decision, record_uuid: 63848919-76e6-4434-a8d0-80ab2f5d920d, record_title: "Spend is chosen by the group, fast mode passes only reversible contained assumptions, and a stalled step pauses"}
---

# Judge whether a convergence round progressed, and raise a missed approach as a challenge

## What

A way to tell whether a round of convergence work made progress: the agents' own claims, a closed-question guardrail, or both. When a run fails to converge because the agents' approach lacked something, rerun it to convergence and also raise what was missing as a challenge for the maintainer, so the process improves.

## Why It Matters

Several naming runs came back unresolved, were told to continue, and then reached an answer. Each such stop costs a feedback cycle with the maintainer. Stopping too late spends tokens circling.

## Context to Resume

Found during: Planning, 2026-11-25.

- A run that is going nowhere should not circle forever, but if another round or two would reach a standards-conformant answer, it should run. Agent claims or a Jev test might tell stalling from progress.
- The stall rule: `decision:2026-11-24-spend-is-chosen-by-the-group-and-fast-mode-passes-only-reversible-assumptions`. The revised tiers (quick, standard, relaxed) are the steward's.
