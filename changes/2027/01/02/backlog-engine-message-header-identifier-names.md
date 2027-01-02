---
change_uuid: 01a2d481-671b-74e4-97ed-c64fb272d770
change_slug: backlog-engine-message-header-identifier-names
title: "Backlog: the engine-message header names each identifier by what it holds"
record_schema_version: 1
scope: repository
concerns: [vocabulary]
changed_paths: [backlog/engine-message-header-names-each-identifier-by-what-it-holds.md]
---

# Backlog: the engine-message header names each identifier by what it holds

## Change

`backlog:engine-message-header-names-each-identifier-by-what-it-holds` is added. It says the engine-message header's bare `request`, `ask` and `engine` break the one-name rule, with its trigger, the gap meanwhile and the intended shape.

## Rationale

The steward now gives a record's identifier one qualified name in its code, events and flags. The kernel's message header still names the same values by bare words, so one value has two names across the boundary between an engine and its steward. Renaming the header is a kernel shape change that needs a Decision of its own, so it is recorded rather than made here.

## Governing Standards

- `convergence-engine-standards` `standard-modules/general/naming-rules/guidelines/naming.md`, `naming-rules#one-name-system-wide`: a field keeps one name everywhere it travels.
- `guideline:writing-records` § Every Record: a backlog item holds its defined target, trigger and known gap.

## Consequences

- No pattern, tool or Decision changes here.
