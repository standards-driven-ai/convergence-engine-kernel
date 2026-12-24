---
backlog_item_uuid: 0b8eaab5-b5bc-4aee-ae2a-0de00d99b7f1
backlog_item_slug: prerequisite-engines
title: "Whether prerequisite work runs in dedicated engines or in standard modules, weighed on token cost and response time"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-11-23
trigger: "Engines that depend on the result of another engine are built and their token cost and response time can be measured"
concerns: [repository-structure, efficiency]
cites_decisions:
  - {record_kind: decision, record_uuid: 063c559d-026d-4e13-9cac-4caaadcb911a, record_title: "Discipline, standard module and engine"}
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
