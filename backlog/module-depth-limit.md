---
backlog_item_uuid: 474336cb-7a45-4080-aae7-8e37206bf69a
backlog_item_slug: module-depth-limit
title: "A limit on what one request through a chain of standard modules hands a session"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
trigger: "The first real standard module whose request returns more than a session should be handed"
concerns: [standards-packages]
cites_decisions:
  - {record_kind: decision, record_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, record_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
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
