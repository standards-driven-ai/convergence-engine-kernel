---
backlog_item_uuid: 19556d23-3f29-4933-bf35-2675293e9d22
backlog_item_slug: conflicts-among-combined-standards
title: "Finding and ruling conflicts among combined standards"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "The first group that combines two or more standard modules or packages for one discipline"
concerns: [standards-packages]
cites_decisions:
  - {record_kind: decision, record_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, record_title: "Standards packages are selected and composed by each group"}
---

# Finding and ruling conflicts among combined standards

## What

A way to identify the conflicts among standards a group has combined from several standard modules or packages, to guide the group's override rulings that resolve them, and, if the group wants, to make the result shareable: combine the standard modules, rule the conflicts, and publish the whole as a new standards package.

## Why It Matters

A group may now combine several standard modules or packages for one discipline, and its rulings settle conflicts between them (`decision:2026-11-25-standards-packages-are-selected-and-composed`). A conflict nobody notices is ruled differently by each session, which is the variance an engine exists to remove. Without a way to publish the result, every group that wants the same combination rules the same conflicts again.

## Context to Resume

Found during: The kernel's early planning.

- The first engine built stops on a conflict between packages and checks its playbooks with `PLAYBOOK_COMPLETE`. That covers one ruling package per action; it does not compare what two packages say about the same thing.
- Overrides and their precedence: `guideline:repository-routing` § Selecting, Combining and Overriding Standards.
- Open: whether conflicts can be found by a program (packages declaring what they govern) or need a judgment step, and where the tool lives (kernel, or `convergence-engine-standards` once it exists).

## Intended Shape

1. **Identify.** Given the standard modules and packages a group combines, list every pair of standards that govern the same action or the same result and say different things.
2. **Guide the rulings.** Present each conflict to the group with the options, and record the group's ruling as an override in its workspace.
3. **Share, if wanted.** Package the combination and its rulings as a new standards package, publishable like any other.
