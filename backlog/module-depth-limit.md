---
backlog_item_uuid: 474336cb-7a45-4080-aae7-8e37206bf69a
backlog_item_slug: module-depth-limit
title: "A limit on what one request through a chain of standard modules hands a session"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first real standard module whose request returns more than a session should be handed"
concerns: [standard-modules]
cites_decisions:
  - {document_kind: decision, document_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, document_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
---

# A limit on what one request through a chain of standard modules hands a session

## What

A limit on the statements one request returns when a standard module's citations are followed to the end inside the lock. Depth itself is not capped: lint reports each standard module's depth and closure size as a notice (`MODULE_DEPTH`).

## Why It Matters

Loading costs nothing more at any depth once the lock is closed (100 standard modules loaded in 0.16 s at every depth tried, 2026-12-04), but a deep chain enlarges what a session is handed: 14 statements at depth 1, 331 at depth 50 on synthetic standard modules. Meanwhile nothing stops a deep chain; the notice shows it.

## Context to Resume

Found during: The third standards-organization consideration, on chains of required standard modules.

- `decision:2026-12-02-modules-are-declared-pinned-and-loaded-by-the-kernel` § Decision, Depth reported, not capped.
- A fixed depth (a notice above 3, a failure above 5) was considered and dropped: no run supports a number, the first ten standards already reach 3, and depth costs no time.

## Intended Shape

A per-request statement limit in the context tool, with the standard module whose chain exceeds it named, set from the first real case.
