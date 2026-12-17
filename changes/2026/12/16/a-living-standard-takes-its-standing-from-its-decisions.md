---
change_uuid: 01a28108-3d74-71c3-8552-275a5f237837
change_slug: a-living-standard-takes-its-standing-from-its-decisions
title: "A living standard takes its standing from the Decisions that back it"
record_schema_version: 2
scope: repository
concerns: [decision-records, change-control]
covers_records: [{record_uuid: d71a421a-2164-481c-a0cf-3ff965078097, effect: added}, {record_uuid: 1ffb8b3b-ce20-415f-a8eb-3a0b0f2fcab1, effect: altered}, {record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by_engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb
---

# A living standard takes its standing from the Decisions that back it

## Change

A living record and a standard module's manifest store no `draft` standing: whether an `active` standard is in force is computed from the marks of the Decisions it names. `DRAFT_AFTER_RATIFICATION` and the manual step at ratification are removed, `STORED_STANDING` refuses a stored draft, two `engine-migrate` steps turn stored drafts into `active`, templates start `active`, and `STANDARD_BACKED` fails closed.

## Rationale

The request asked to retire the stored draft and compute a living standard's standing as a sealed record's already is, and to block any standard that would merge with no Decision behind it. The stored value copied what the marks hold, kept in step by hand, and had drifted in twenty-nine records across two repositories.

## Governing Standards

- `decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it`, the ruling applied here, with the two Decisions its header names as revised.
- `guideline:shapes-and-migrations`: the stored drafts change by kernel migration steps, never by hand.

## Consequences

`guideline:members-and-grants` and `artifact-types/registry.md` are edited to match, under the Changes in this pull request that already alter them. A repository moving its kernel pin runs `engine-migrate` to store `active` where it stored draft; its standards backed by ratified Decisions read as active with no further edit. `STANDARD_BACKED` can no longer be lowered or waived.
