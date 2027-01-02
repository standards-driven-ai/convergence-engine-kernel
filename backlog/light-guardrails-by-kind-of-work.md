---
backlog_item_uuid: 80484e3c-2676-4c0b-b496-b47730ad8412
backlog_item_slug: light-guardrails-by-kind-of-work
title: "Test whether some kinds of work need only light guardrails instead of the full review battery"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-26
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The writing voice exists and can be checked by a short sample"
concerns: [guardrails, efficiency]
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
  - {document_kind: decision, document_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f, document_title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent"}
---

# Test whether some kinds of work need only light guardrails instead of the full review battery

## What

An experiment: for short work in a known shape (adapting material the maintainer already wrote, a standard but customized reply), check whether a closed-question guardrail that a short sample applies all of a voice's guidance and matches the voice is enough, instead of the full battery. Long pieces explaining complex or new ideas keep the full battery.

## Why It Matters

Posts would come out in the voice without waiting minutes, at a tiny cost per check. If it holds, other kinds of work may be similar, and the kernel, engines and standards would need a way to tell kinds of work apart and give each its level of checking. If it does not hold, reliability wins.

## Context to Resume

Found during: Planning, 2026-11-26.

- To explore: a mode in which the full guardrail review battery, including all of the kernel's guardrails, does not run, and whether a small, requested writing sample can still be made to apply all of the guidance specific to a voice.
- An exploration, not a ruling.
