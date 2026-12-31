---
backlog_item_uuid: 19556d23-3f29-4933-bf35-2675293e9d22
backlog_item_slug: conflicts-among-combined-standards
title: "Finding and ruling conflicts among combined standards"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first group that combines two or more standard modules for one discipline"
concerns: [standard-modules]
cites_decisions:
  - {document_kind: decision, document_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, document_title: "Standard modules are selected and composed by each group"}
---

# Finding and ruling conflicts among combined standards

## What

A way to identify the conflicts among standards a group has combined from several standard modules, to guide the group's override rulings that resolve them, and, if the group wants, to make the result shareable: combine the standard modules, rule the conflicts, and publish the whole as a composition (`backlog:curated-compositions-of-standard-modules`).

## Why It Matters

A group may now combine several standard modules for one discipline, and its rulings settle conflicts between them (`decision:2026-11-25-standard-modules-are-selected-and-composed`). A conflict nobody notices is ruled differently by each session, which is the variance an engine exists to remove. Without a way to publish the result, every group that wants the same combination rules the same conflicts again.

## Context to Resume

Found during: The kernel's early planning.

- The first engine built stops on a conflict between standard modules and checks its playbooks with `PLAYBOOK_COMPLETE`. That covers one ruling standard module per action; it does not compare what two standard modules say about the same thing.
- Overrides and their precedence: `guideline:repository-routing` § Selecting, Combining and Overriding Standards.
- Open: whether conflicts can be found by a program (standard modules declaring what they govern) or need a judgment step, and where the tool lives (kernel, or `convergence-engine-standards` once it exists).

## Intended Shape

1. **Identify.** Given the standard modules a group combines, list every pair of standards that govern the same action or the same result and say different things.
2. **Guide the rulings.** Present each conflict to the group with the options, and record the group's ruling as an override in its workspace.
3. **Share, if wanted.** Publish the combination and its rulings as a composition of standard modules (`backlog:curated-compositions-of-standard-modules`).
