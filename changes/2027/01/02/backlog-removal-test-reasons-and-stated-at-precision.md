---
change_uuid: 01a2d45f-bea3-7655-9333-551c99aef286
change_slug: backlog-removal-test-reasons-and-stated-at-precision
title: "Backlog: the removal test keeps every reason for a ruling, and a mark's stated_at has a fixed precision"
record_schema_version: 1
scope: repository
concerns: [decision-records]
changed_paths: [backlog/the-removal-test-keeps-every-reason-given-for-a-ruling.md, backlog/a-marks-stated-at-has-a-fixed-precision.md]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
---

# Backlog: the removal test keeps every reason for a ruling, and a mark's stated_at has a fixed precision

## Change

Two backlog items are added: `backlog:the-removal-test-keeps-every-reason-given-for-a-ruling`, that the removal test for a Decision's passages keep any reason given for the ruling, not only the reasons for or against an option; and `backlog:a-marks-stated-at-has-a-fixed-precision`, that `engine-record ratify` write a mark's `stated_at` at one fixed precision.

## Rationale

Both were found in the Change-support work's review battery run 5 (`convergence-engine-kernel` `guard-log/2027-01-02-0229-r10-reorder-01a2d43b-fb1d-7066-9a3a-4a54fb29f415.yaml` on the `kernel/change-support` branch): a Decision's only stated reason was cut there and had to be restored, and the ratify tool wrote a stated time to the microsecond where it was stated in milliseconds. Each is recorded with its target, trigger and known gap, so neither is lost while the work that found it continues.

## Governing Standards

- `guideline:writing-records` § Every Record: a backlog item holds its defined target, trigger and known gap.
- `guideline:review-battery`: the battery's findings that are not fixed in the run are recorded.

## Consequences

- The first item is related to `backlog:a-cut-proposed-in-a-battery-run-is-confirmed-by-a-second-reviewer`, which would catch such a cut after it is proposed.
- No standard, tool or Decision changes here.
