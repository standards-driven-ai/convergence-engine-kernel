---
change_uuid: 01a2bff0-0668-76b1-a5c7-408752e9ca9f
change_slug: token-efficiency-checks-decisions-for-noise
title: "Token efficiency checks each changed Decision for a passage it loses nothing without"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records, guardrails]
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_records: [{record_uuid: 308708dc-a816-4efe-95c2-7a16070cb644, effect: altered}, {record_uuid: 06f5f420-868a-41df-bb34-18fc19554550, effect: added}, {record_uuid: 8390e387-6e18-4442-8665-c6957c90fca6, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records", section: "Decisions", version: v1+237837}
---

# Token efficiency checks each changed Decision for a passage it loses nothing without

## Change

`guardrail:token-efficiency` gains a checklist item: a changed Decision holds no passage it loses nothing without, tested by removing the passage and asking whether the Decision keeps its purpose, clarity, Rationale, chosen option, options, the weighing between them and each option's advantages and disadvantages. A passage that fails the test is a `violation`; the guardrail's other findings stay `advisory`. Its reviewer, `agent-definition:guard-token-efficiency`, is rewritten by `engine-review write-reviewers` and installed. The draft directive `decision:2026-12-28-a-passage-a-decision-loses-nothing-without-is-cut`, added here, backs it and revises the earlier Decision behind `guideline:writing-records` § Decisions, 7; the guideline's sharpened rule 7 is committed under `change:a-living-standard-takes-its-standing-from-its-decisions`, that guideline's altering Change in this pull request.

## Rationale

The maintainer ruled that Decisions are kept lean by a removal test and that an existing guardrail reviewing changed Decisions asks it at violation severity, with no new guardrail. Token efficiency already reviews records for bloat, so the item joins its checklist.

## Consequences

Each review battery run asks the test of every changed Decision. Existing Decisions meet it when next changed.
