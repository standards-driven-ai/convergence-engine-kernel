---
decision_uuid: 06f5f420-868a-41df-bb34-18fc19554550
decision_slug: 2026-12-28-a-passage-a-decision-loses-nothing-without-is-cut
title: "A passage a Decision loses nothing without is cut, and token-efficiency checks every changed Decision for one"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [decision-records, efficiency, guardrails]
decision_form: directive
revises:
  - {record_kind: decision, record_uuid: 20de4edd-61ce-4074-9da9-8eb5cbad93ac, record_title: "A Decision carries its reasons in its options and Rationale, and records hold only what serves them", section: Decision}
cites_guardrails:
  - {record_kind: guardrail, record_uuid: 308708dc-a816-4efe-95c2-7a16070cb644, record_title: "Token Efficiency"}
---

# A passage a Decision loses nothing without is cut, and token-efficiency checks every changed Decision for one

## Challenge Statement

`guideline:writing-records` § Decisions, 7, already says a Decision holds only what its point needs, but it gives a writer no way to tell a needed passage from a true but idle one, and no review asks it. Decisions written by agents carry what the agent considered on its way to the ruling: paths it tried and dropped, checks it ran, context that explains nothing about the choice. Every such sentence is read each time the Decision is loaded, and it buries the argument a later reader needs to judge whether the ruling still holds.

## Decision

1. **A passage is tested by removing it.** If the Decision loses nothing of its purpose, its clarity, its Rationale, its chosen option, its options, the weighing between them, or any option's advantages and disadvantages, the passage is noise and is cut. What was turned over on the way to the ruling and has no bearing on it is cut by the same test. The rule is stated in `guideline:writing-records` § Decisions, 7.
2. **`guardrail:token-efficiency` asks the test of every changed Decision**, as an item of its checklist, and a passage the test finds to be noise is a `violation`. No new guardrail is created: token-efficiency already reviews records for bloat.

## Rationale

The rule already existed in words that left the judgement to instinct; a test a writer and a reviewer can both apply makes it checkable. Removal is the test because it asks the only question that matters for a passage: what the Decision would lose. The list of what may be lost is the Decision's own structure, so the test never cuts the reasoning the template is there to hold. Putting the check in the guardrail that already reviews records for bloat keeps one question per concern and adds no reviewer to run. Its severity is `violation` for Decisions because a Decision is read in full whenever it is opened to judge a ruling, so noise there costs every later reader.

**When to revisit:** if the check is found cutting reasons a later reader needed, which would call for a narrower list of what counts as loss; or if Decisions still carry noise after review, which would call for a lint aid such as a length signal.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- Every changed Decision is read once more for noise in each review battery run; reviewers cut or flag the passages that fail the test.
- Existing Decisions are not swept; each meets the test when it is next changed.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
