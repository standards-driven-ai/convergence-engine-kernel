---
backlog_item_uuid: 0b8eaab5-b5bc-4aee-ae2a-0de00d99b7f1
backlog_item_slug: prerequisite-engines
title: "Whether prerequisite work runs in dedicated engines or in standard modules, weighed on token cost and response time"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-23
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Engines that depend on the result of another engine are built and their token cost and response time can be measured"
concerns: [repository-structure, efficiency]
cites_decisions:
  - {document_kind: decision, document_uuid: 063c559d-026d-4e13-9cac-4caaadcb911a, document_title: "Discipline, standard module and engine"}
---

# Whether prerequisite work runs in dedicated engines or in standard modules, weighed on token cost and response time

## What

Decide whether work that other engines need first (a prerequisite) always runs in a dedicated engine, as a general rule, or sometimes runs inside the dependent engine.

## Why It Matters

A general rule is easier to follow. Coordinating engines through the steward costs tokens and time. A less simple arrangement is acceptable for a noticeable gain in performance or cost.

## Context to Resume

Found during: Planning, 2026-11-23.

- Dedicated prerequisite engines might be better. A general rule is easier to follow, weighed against token efficiency and how long agents take to respond; being less simple is worthwhile only for a noticeable performance improvement or cost reduction. This is revisited once those details are known.
- The discipline test and the module-or-engine outcomes: `decision:2026-11-25-discipline-module-and-engine`.
