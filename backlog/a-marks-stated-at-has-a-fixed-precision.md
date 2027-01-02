---
backlog_item_uuid: 0fca2f48-d72b-4c48-92cf-56c6aebe8ec8
backlog_item_slug: a-marks-stated-at-has-a-fixed-precision
title: "A mark's stated_at is written at a fixed precision"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [debt]
discovered_on: 2027-01-02
discovered_by: "The Change-support work's review battery run 5"
trigger: "on-request"
concerns: [decision-records]
related_records:
  - {record_kind: guideline, record_uuid: 88e96158-457b-49cf-9154-030eb3237b34, record_title: "Members, Grants and Ratification"}
---

# A mark's stated_at is written at a fixed precision

## What

`engine-record ratify` writes a mark's `stated_at` at whatever precision it was given: a time given to the second is written to the second, and a time with a fraction is written to the microsecond (`2027-01-02T02:02:14.082Z` is written `2027-01-02T02:02:14.082000Z`; `utc_text` in `src/convergence_engine_kernel/utc_times.py` writes Python's `isoformat`). The times members state are given in milliseconds. A mark's `stated_at` should be written at one fixed precision.

## Why It Matters

The known gap meanwhile: two marks for the same statement can differ in text, and a written mark shows three trailing zeros no statement carried, so a reader cannot tell the precision the time was stated at. Found in the Change-support work's battery run 5 (`convergence-engine-kernel` `guard-log/2027-01-02-0229-r10-reorder-01a2d43b-fb1d-7066-9a3a-4a54fb29f415.yaml` on the `kernel/change-support` branch).

## Context to Resume

- Options: milliseconds, matching the stated times; or seconds, dropping any fraction. A time given more precisely than the fixed precision would be refused or rounded; which is open.
- Whether the other times the kernel writes take the same fixed precision is open.
- The lint check on a mark (`_statement_problems` in `src/convergence_engine_kernel/lint/checks.py`) would check the precision too, and marks already written at another precision would need a migration step or an allowance.

## Intended Shape

`stated_at` is always written as `YYYY-MM-DDTHH:MM:SS.sssZ` (milliseconds) by the tool, lint reports a mark at another precision, and a shape step brings existing marks to it, with tests both ways.
