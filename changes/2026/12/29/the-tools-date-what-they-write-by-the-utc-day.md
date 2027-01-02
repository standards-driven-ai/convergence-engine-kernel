---
change_uuid: 01a2bff3-5211-774f-9f1b-241e2ca91e50
change_slug: the-tools-date-what-they-write-by-the-utc-day
title: "The tools date what they write and compare by the UTC day, never the machine's local one"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control, decision-records]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Every Document", version: v1+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The tools date what they write and compare by the UTC day, never the machine's local one

## Change

The kernel's tools take the date they write or compare from one clock in UTC, `convergence_engine_kernel.clock`, never from the machine's local zone. `engine-record` dates every record it creates by the UTC day: a Decision's `decided_on`, its slug and its month folder, a backlog item's `discovered_on`, an objection's and a waiver's date and folder, a fact's `concluded_on`, a grant's start, a declared kind's dated slug and home, and a ratification mark's `ratified_on`; its `now`, which tests replace, is that clock, and `sign-statement` reads it too. `engine-review` names its reports and the review context by the UTC day and selects guardrails against it, and `engine-scaffold` dates a new engine's first records by it. A test fails on any call in the kernel's code that reads a local or naive clock (`date.today()`, `datetime.now()` with no zone, `utcnow()`, `fromtimestamp` with no zone).

## Rationale

`engine-record` set its default date from `datetime.date.today()`, the machine's local date, so a Decision made at 03:50 UTC on a machine west of UTC came out dated the day before, against `guideline:writing-documents` § Every Document, which makes every date, a slug's and a file name's included, the UTC date. The same local read sat in `engine-review` and `engine-scaffold`. The root cause was a clock read in each tool rather than one UTC clock; `engine-record` already kept a replaceable UTC clock for an Assumption's `assumed_at`, so that clock moves to its own module and every tool reads it, rather than a new one being made. The tests set a local zone whose date differs from UTC's, so they fail on the old code.

## Consequences

A record's date no longer depends on where the session runs, and a tool's report files sort by one calendar. A new tool reads the date from the clock module; the tripwire test refuses a local clock read anywhere in the kernel's code.
