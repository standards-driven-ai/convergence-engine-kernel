---
backlog_item_uuid: bc6e07f1-79fb-468c-a5e2-7aa24fb0982e
backlog_item_slug: results-and-records-of-actions
title: "Distinguish an engine's results from the records of actions it took"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-07
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "The kernel defines `result` or `result kind` as a term, or the first engine whose work is an action declares what it produces"
concerns: [vocabulary, repository-structure]
cites_registries:
  - {record_kind: registry, record_uuid: 423a5a7a-9e59-4f69-81bb-058f8205ff48, record_title: "Kernel Terms"}
cites_decisions:
  - {record_kind: decision, record_uuid: 063c559d-026d-4e13-9cac-4caaadcb911a, record_title: "Discipline, standard module and engine"}
---

# Distinguish an engine's results from the records of actions it took

## What

Not every engine stores a result. Some produce a result that is kept and built on: a technical system design, a use case. Others act: posting content, sending a message, releasing something. An engine that acts keeps records of the actions it took, and those are records, not results. The kernel's terms define `record` but not `result`, and nothing says that an engine's output may be an action with a record of it rather than a stored result.

## Why It Matters

Without the distinction, a description of an engine ("holds the results and the record of how they were made") reads as if every engine stores results, which is inaccurate for engines that act. An engine whose work is an action could also be pressed to invent a result kind it does not need, or to store its records where results live.

## Context to Resume

Found during: General points harvested from reasons given for writing edits.

- Source: reasons given for an edit that added "when applicable" to a description saying an engine holds its results.
- The discipline definition already separates effect classes (`decision:2026-11-25-discipline-module-and-engine`), so an acting engine is foreseen; its output is what is undefined.

## Intended Shape

A `result` term in `registry:terms`: what an engine produces for others to build on, of a declared result kind, stored where its kind says; beside it, a sentence that an engine whose work is an action keeps a record of each action and may produce no result.
