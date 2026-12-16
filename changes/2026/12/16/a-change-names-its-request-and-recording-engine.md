---
change_uuid: 01a27cea-d8a5-712c-be6b-6ecb900291ef
change_slug: a-change-names-its-request-and-recording-engine
title: "A Change names the records it covers, what asked for it and the engine that recorded it"
record_schema_version: 2
scope: repository
concerns: [change-control]
covers_records: [{record_uuid: eff52fe4-81ef-4445-b9d5-4fda99dd7fd8, effect: added}, {record_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {record_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, effect: altered}, {record_uuid: 19bc8e43-66df-4e1a-b870-5a64572d3074, effect: altered}, {record_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579, effect: added}, {record_uuid: 06dcfea7-20e0-40d3-854f-83bf358389a2, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by_engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb
---

# A Change names the records it covers, what asked for it and the engine that recorded it

## Change

The change kind gains `requested_in`, `request_uuid` and `recorded_by_engine_uuid`; `covers_records` takes its effects from `registry:change-effects`; `changed_paths` is stored only where squash merging is allowed; `changes_required` and `squash_merge_allowed` join `.engine-lint.yaml`.

## Rationale

The maintainer ruled the new Change fields and that stored paths exist only where squash merging can destroy the commit-to-Change link.

## Governing Standards

- `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-recorded-it` (unratified, directive).
- `decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on` (unratified, directive): `changed_paths` only where squash is on.
- `artifact-types/registry.md` § Change, `registry:change-origins`, `registry:configuration-keys`.

## Consequences

`CHANGE_REQUEST_LINK` and `CHANGE_PATHS_POLICY` check the fields; sign-off reads a Change's paths from its commits where it stores none. These fields raise no schema version, since each is optional; the kind moves from 1 to 2 for `cites_decisions` (`change:records-cite-others-in-typed-fields`).
