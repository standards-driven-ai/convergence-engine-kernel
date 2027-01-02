---
backlog_item_uuid: a596b981-203d-4532-98d2-ab64ff7308a3
backlog_item_slug: standards-cohesion-check
title: "A check that a standard is well formed and cohesive"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Others begin contributing standards, or building their own"
concerns: [guardrails, standard-modules]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 19556d23-3f29-4933-bf35-2675293e9d22, document_title: "Finding and ruling conflicts among combined standards"}
---

# A check that a standard is well formed and cohesive

## What

A process that checks whether a standard is well formed and cohesive: that it does not contradict itself and is clear enough to apply.

## Why It Matters

A standard that contradicts itself or is unclear will not work. Once others contribute or build their own standards, the check tells them early when a standard would backfire or disappoint.

## Context to Resume

Found during: Planning, 2026-11-28.

- A standard that contradicts itself or is unclear will not work. This needs in-depth consideration and care, since optimal standards are a prerequisite for success.
- Conflicts between standards combined in one selection are a different concern: `backlog:conflicts-among-combined-standards`.
- **Fit to settle a choice.** Agents can apply a statement about a value a project picks without asking anyone only when the statement is fit for it (`decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`, rule 11). The check looks for:
  - its tier: only a fixed guarantee or a firm quality can settle a value, so a statement meant to settle one is placed in one of those tiers, and no mark beside it is read; where it settles, a closed list of options, each with the circumstance that calls for it. Under a bare ceiling, independent agents chose values several times apart; under graded options, the value named;
  - each option's circumstance stated as a fact a project can have on record;
  - a bound that gives both sides, or says which side is open on purpose; advice and defaults told apart from a rule;
  - which costs the statement weighed, and which steps go to the owner;
  - for a protective value, what else must hold with it.
- **A way to run the check.** Give the statement and written cases to several independent agents on different grades of model. One value from all of them on a clean case is not enough: at the edge of two options, four agents gave one value under a statement that did not select it. The cases include the edges between options and a fact left out, and the statement passes only when the agents give the named value on the clean cases and say "not settled" on the others.
