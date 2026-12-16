---
change_uuid: 01a27cea-df39-76bc-9803-6bef22720e4b
change_slug: the-context-tool-shows-a-living-record-since-cited
title: "The context tool shows what changed in a living record since it was cited"
record_schema_version: 1
scope: repository
concerns: [change-control]
covers_records: [{record_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, effect: altered}, {record_uuid: 432ca2fd-9c13-410b-82f8-374385b0f3a2, effect: added}, {record_uuid: e0d340cb-7e0e-4c18-820e-cd3e8d7fb3ad, effect: corrected}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by_engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb
---

# The context tool shows what changed in a living record since it was cited

## Change

`engine-context-retrieval since-cited` shows, for each relationship to a living record, the text at the cited version, the current text, their diff, and the Changes between, marked altering or correcting.

## Rationale

The maintainer ruled that the context tool give this view when it follows a relationship to a living record.

## Governing Standards

- `decision:2026-12-15-the-context-tool-shows-what-changed-in-a-living-record-since-it-was-cited` (unratified).
- `guideline:finding-context` § Following a Citation to a Living Record. The cited version is read by one function, `versions.queries.cited_commit`, because the citation's form awaits a ruling.

## Consequences

`trace --follow` points to the view when it reaches a living record. When the citation's version form is ruled, that one function changes.
