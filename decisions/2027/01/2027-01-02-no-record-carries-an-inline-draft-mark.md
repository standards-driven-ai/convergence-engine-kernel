---
decision_uuid: 3d3f72f1-9e58-4272-b67e-ae91a665ce01
decision_slug: 2027-01-02-no-record-carries-an-inline-draft-mark
title: "No record carries an inline draft mark: what a Change adds is draft until its mark is in"
record_schema_version: 1
scope: repository
decided_on: 2027-01-02
concerns: [decision-records, documentation]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T03:13:07.424000Z"}
related_records:
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records"}
---

# No record carries an inline draft mark: what a Change adds is draft until its mark is in

## Challenge Statement

Sessions have labelled text as a draft inside records: "(a draft)" beside a citation of a Decision not yet ratified, or a marker on a passage awaiting approval. Such a label restates a standing the cited record already states in its own header, and it goes stale the moment the mark lands. In one review a citation still called a Decision "a draft" after the Decision had been ratified in the same pull request.

## Decision

1. **No record carries an inline mark that part of it, or a record it cites, is a draft.** A record's standing is stated once, in its own header (`standing` and its `ratified` mark), and a record citing it never restates it.
2. **While a Change is in flight, what it adds or alters is draft until its mark is in.** The pull request's diff shows what is new; nothing inside the records needs to say so.

The rule: `guideline:writing-records` § Every Record.

## Rationale

A standing is one fact with one home. Stating it again beside every citation makes a second copy that nothing keeps current, and the mark that ends the draft changes the header alone. The diff already tells a reviewer exactly what the Change adds, so an inline label adds nothing a reader needs.

**When to revisit:** when a reader needs to see, outside the pull request, which parts of a record are unratified, such as a record read from a branch by a tool that shows no diff.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:writing-records` § Every Record states the rule.
- An inline draft label found in review is removed, and the cited record's header is left to state its standing.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
