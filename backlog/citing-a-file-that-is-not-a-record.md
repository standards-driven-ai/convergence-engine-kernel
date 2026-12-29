---
backlog_item_uuid: 2ea074a1-ef47-49e0-942d-975fc14d1f0a
backlog_item_slug: citing-a-file-that-is-not-a-record
title: "Citing a file that is not a record"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "An engine needs to cite, as an input, a file that is not a record"
concerns: [vocabulary, decision-records]
cites_decisions:
  - {record_kind: decision, record_uuid: b650260b-f840-42f7-b564-26a30f73d99c, record_title: "A record cites another in a field named for the cited kind, and no field holds a relationship generically"}
---

# Citing a file that is not a record

## What

A field in which a record names, as one of its inputs, a file that is not a record: code, a configuration file, a procedure. `related_paths` held such paths until it was removed from every kind (`decision:2026-12-15-a-record-cites-another-in-a-field-named-for-its-kind`); a record now names such a file in its prose.

## Why It Matters

A path in prose is invisible to the context tool's `trace` and to lint's check that the path exists, so a moved or deleted file is not caught where a record depends on it. No engine has needed that yet: the paths records held annotated what they concern rather than what they read.

## Context to Resume

Found during: Removing related_paths from every kind, 2026-12-15.

- `engine-migrate`'s step `records-with-typed-relationships` drops the field; what each record held stays in git's history, and a repository's pin-move pull request shows it in its diff.
- In the kernel, 21 records held it: six patterns named the code that reads or writes their shape, three backlog items and twelve Decisions named the guidelines, configuration and code they concern.
- A guardrail's `mechanism` still holds the paths that carry it out; it is a `paths` field of one meaning, and the form a new field would follow.

## Intended Shape

A `paths` field named for the one relationship it states, by the naming form of `pattern:relationship-field-names` (for example `reads_paths` for the files a record takes as input), declared on the kind whose records need it, with the first record that does. Trigger: an engine needs to cite, as an input, a file that is not a record.
