---
backlog_item_uuid: 5d3bd378-9f18-4e67-9250-f3854e8f2ec2
backlog_item_slug: measure-intake-and-review
title: "Measures of intake, review and standards use, each an advanced opt-in"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-25
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The member configuration has its advanced section exists (decision:2026-11-26-measurement-is-an-advanced-opt-in)"
concerns: [efficiency, guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, document_title: "Measurement that costs tokens or time is an advanced opt-in"}
---

# Measures of intake, review and standards use, each an advanced opt-in

## What

Measures wanted, each with its own switch:

1. Intake attestations, paired with guardrail runs, including how often a guardrail has to remind an agent to run the intake attestation. If often, consider hooks that fire the attestation.
2. Separate requests per session, and whether each was done, deferred or declined; deferrals flagged at the start versus found at the end; guardrail findings depending on whether intake ran in full.
3. Questions put to a person that the standards already answered.
4. New Decisions sent for ratification over time.
5. Work sent back by review per pull request.
6. How often the two blind readers agree.
7. Standards that are never loaded or cited.

## Why It Matters

Each measure shows where the engines waste a person's attention or tokens, so the process can be refined.

## Context to Resume

Found during: Planning, 2026-11-25.

- Measure 1 began as measuring the intake attestations, possibly paired with guardrail runs; measures 3 to 7 were proposed by the agent and accepted.
- The maintainer opts in to every such measure (`decision:2026-11-26-measurement-is-an-advanced-opt-in`).
