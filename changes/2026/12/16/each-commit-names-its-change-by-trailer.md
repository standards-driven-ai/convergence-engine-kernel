---
change_uuid: 01a27cea-dbe7-7324-a5d6-ce704d957424
change_slug: each-commit-names-its-change-by-trailer
title: "Each commit names its one Change by trailer: the hook, the repair and the range checks"
record_schema_version: 2
scope: repository
concerns: [change-control]
covers_records: [{record_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, effect: added}, {record_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, effect: added}, {record_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, effect: added}, {record_uuid: 5f9f2d1b-4859-42c0-9da2-4dfdb027db2d, effect: added}, {record_uuid: 1bb37259-c1cf-4103-aa27-93796b09cea0, effect: added}, {record_uuid: 708df53b-36c5-486a-bbaf-9c69d9425f5a, effect: added}, {record_uuid: a2f3e875-c2d8-406d-93cb-8121208bebe8, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by_engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb
---

# Each commit names its one Change by trailer: the hook, the repair and the range checks

## Change

Every commit names its one Change in a `Change-UUID` trailer, added by the `commit-msg` hook by a fixed rule; `add-missing-change-trailers` repairs unpushed commits; `engine-lint commits` checks a range; the kernel and new engines install the hook and a `commits` workflow.

## Rationale

The maintainer asked for full support for Change records and commit trailers, tested enough to switch on in every repository.

## Governing Standards

- `decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers` (unratified, directive).
- `decision:2026-12-15-each-commit-names-its-one-change-by-trailer` (unratified): the assignment rule.
- `decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on` (unratified, directive).
- `guideline:changes-and-commits` states all of it.

## Consequences

`changes_required` is on by default, in the kernel too; an engine meets it in the pull request that moves its kernel pin, which installs the hooks and records its first Change (`backlog:changes-required-in-every-repository`). A `pre-push` hook runs `engine-lint commits` over what a push sends. The remaining deferrals are in `backlog:change-and-commit-deferrals`.
