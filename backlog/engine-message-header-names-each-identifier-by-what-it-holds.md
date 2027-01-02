---
backlog_item_uuid: 37c088bf-774b-4082-96c0-45858281cbe9
backlog_item_slug: engine-message-header-names-each-identifier-by-what-it-holds
title: "The engine-message header names each identifier by what it holds"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [improvement]
discovered_on: 2027-01-02
discovered_by: "The steward's work giving a record's identifier one qualified name everywhere"
trigger: "Before the kernel's first release tag, after which renaming a header field breaks every engine's queue; sooner if an engine selects the naming-rules standard module"
concerns: [vocabulary]
related_records:
  - {record_kind: pattern, record_uuid: 28b8b2b9-d84a-46d8-aede-f95f209c878e, record_title: "An Engine's Message to Its Steward"}
  - {record_kind: decision, record_uuid: 4a93bdc1-b32e-49f8-8509-d42c1bb0679e, record_title: "An engine frames its messages to the steward to a standard, and checks them before sending"}
---

# The engine-message header names each identifier by what it holds

## What

The header of an engine's message (`pattern:engine-message` § The Header) names three identifiers by a bare word: `request` for the request's identifier, `ask` for the ask's, and `engine` for the engine's slug. The same bare names appear in the `ready` and `blocked` fixed fields (`ask`), in `engine-signal send --ask`, and in the queue's path placeholders (`{request}/{engine}/…`). The standards' naming rule asks that a field keep one name everywhere it travels, variables, files, stores and interfaces included (`convergence-engine-standards` `standard-modules/general/naming-rules/guidelines/naming.md`, `naming-rules#one-name-system-wide`).

## Why It Matters

The steward names these values `request_uuid` and `ask_identifier` in its code, its events and its flags (`steward-convergence-engine` `decisions/2027/01/2027-01-02-a-records-identifier-has-one-qualified-name-everywhere.md`, a draft on the `steward-threads` branch). A message it reads calls the same value `request`. One value then carries two names across the boundary between an engine and its steward, and every reader has to map one to the other.

## Context to Resume

- Found while the steward's identifier names were made one qualified name everywhere. That work left the kernel's engine-message header under its own names, as a kernel change.
- Renaming a header field is a shape change: a new name for the same meaning, with a shape step for messages already kept in queues and outboxes (`guideline:shapes-and-migrations` § Changing a Shape and § Migrating).
- Open question: whether a slug takes a qualified name (`engine_slug`). The steward's Decision kept slugs bare and lists it under its revisit conditions; both should settle it the same way.
- **Gap meanwhile:** the steward maps `request` and `ask` in a message to `request_uuid` and `ask_identifier` when it reads one; nothing checks that the two names stay paired.

## Intended Shape

A Decision renames the header's identifiers to `request_uuid`, `ask_identifier` and, if slugs are qualified, `engine_slug`, with the fixed fields, `engine-signal`'s flags (`--ask-identifier`, the old flag refused naming the new one), the queue's path placeholders, the pattern and its tests moved together, and a shape step for kept messages.
