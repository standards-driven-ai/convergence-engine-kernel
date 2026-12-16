---
change_uuid: 01a27cea-d51e-7049-a4e2-bff71a935a29
change_slug: grants-name-the-engine-that-recorded-a-change
title: "A grant's within names the engines that recorded a Change"
record_schema_version: 1
scope: repository
concerns: [change-control]
covers_records: [{record_uuid: 88e96158-457b-49cf-9154-030eb3237b34, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by_engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb
---

# A grant's within names the engines that recorded a Change

## Change

A grant statement's `within` may name `recorded_by_engine_uuids`, matched against the Change's `recorded_by_engine_uuid`; a mark keeps that engine in `covered_as`, and `["*"]` covers any engine's Change and never a person's own.

## Rationale

The maintainer asked for the `ratify-change` capability to reach the Changes an engine records, wherever they live, without authority over the engine's own repository.

## Governing Standards

- `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-recorded-it` (unratified): the key and its wildcard.
- `guideline:members-and-grants`: the new key sits beside the other `within` keys and follows the whole-value wildcard rule.

## Consequences

A grant may give authority over an engine's work in members' workspaces. Lint does not yet warn on a broad `recorded_by_engine_uuids` held by a non-root (`backlog:change-and-commit-deferrals`).
