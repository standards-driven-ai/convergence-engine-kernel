---
decision_uuid: bc1d560e-067f-4d00-a869-ad10bf354ee5
decision_slug: 2027-01-01-a-correction-keeps-a-decisions-mark-and-the-mark-names-the-correcting-commit
title: "A correction keeps a Decision's mark, and the mark names the correcting commit"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-01
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:42:37Z"}
revises:
  - {document_kind: decision, document_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, document_title: "Ratification is one mark, backed by a member's grant of a capability", section: Decision}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification"}
cites_guardrails:
  - {document_kind: guardrail, document_uuid: 2c0d51a4-de8f-4b11-889c-af78319d8e52, document_title: "Ruling Conformance"}
---

# A correction keeps a Decision's mark, and the mark names the correcting commit

## Challenge Statement

A mark signs a document's text into force, and `guideline:members-and-grants` § Ratifying a Record, 4 had one answer for any edit after it: ratify again over the new text. Review then finds faults in ratified Decisions that change no ruling, such as a citation in the wrong form, a word a lint list bars, or a passage the removal test cuts (`guideline:writing-documents` § Decisions, 7). Each such fix sent an approved Decision back to the member who had already approved what it rules, and a Decision sealed on the default branch could not be marked again at all, so a correction to it left a mark over text it no longer held. A Change already says what kind of edit it made to each document it covers, `corrected` apart from `altered` (`registry:change-effects`), so the facts needed to tell a correction from a change of ruling were recorded but nothing read them for the mark.

## Decision

1. **A correction keeps the mark.** An edit to a ratified Decision's text that review requires and that changes no ruling, made under a Change covering the Decision as `corrected`, leaves its mark in force.
2. **The mark names each correcting commit**, in `corrected_in`, as full commit hashes in the order they were made. `engine-document record-correction PATH --commit …` adds one, and refuses a commit that did not change the document, is not in the history, or whose one Change does not cover the document as `corrected` alone.
3. **An altering change clears the mark.** An edit that changes what the Decision rules is made under a Change covering it as `altered`; the mark is removed and the Decision is ratified again over its new text by the member.
4. **Lint checks every named commit** (`MARK_CORRECTION`): a mark naming a commit that is not such a correction is a finding.
5. **A migration keeps the mark, unnamed.** An edit to a ratified Decision made under a Change covering it as `migrated` leaves its mark in force and adds no entry to `corrected_in`: the migration's Change names the document, and a migration changes its shape, not what it rules.

The rules in full: `guideline:members-and-grants` § Ratifying a Record, 4; the review check: `guardrail:ruling-conformance`.

## Rationale

What a member approves is a ruling, and a correction that leaves every ruling as it was leaves what they approved in force; asking them again spends their attention on nothing they decide and holds work open while it waits. The line between a correction and a change of ruling is already drawn where each edit is made, by the effect its Change records, so the mark reads that line rather than a second judgement made for it. Naming the commit keeps the mark honest about the text it now covers: anyone can read what each correction did, and lint can confirm each one was made as a correction. Clearing the mark on an altering change keeps a ruling the member never saw from standing under their name. The maintainer ruled that a migrating edit keeps the mark without an entry: the migration's Change already names each document it reshapes, so naming its commit in every mark would repeat that record.

**When to revisit:** if a review finds a commit recorded as a correction that changed a ruling, which would call for a check of the edit itself beyond its Change's effect; or if corrections to one Decision become frequent enough that the list of commits hides its history.

## Options Considered

### A correction keeps the mark, which names the correcting commit (chosen)

**Advantages**

- A member is asked again only when a ruling changes.
- A sealed Decision can be corrected without a mark standing over text it does not hold: the mark records the correction.
- The Change's recorded effect decides, so lint checks the rule with no new judgement.

**Disadvantages**

- A commit recorded as a correction but changing a ruling keeps the mark until review catches it; the effect is only as right as the Change that states it.
- The mark grows with each correction.

### Every edit clears the mark and is ratified again

**Advantages**

- The simplest rule: a mark always covers exactly the text the member approved.

**Disadvantages**

- Every correction review requires goes back to the member, though nothing they decide has changed.
- A sealed Decision cannot be marked again, so a correction to it leaves a mark over other text or cannot be made at all.

### A correction keeps the mark, with nothing recorded

**Advantages**

- No field to write or check.

**Disadvantages**

- Nothing shows which text the mark now covers, or that the edit was a correction.
- Lint cannot tell a kept mark over a correction from one over an unapproved change.

## Consequences

- `ratified` takes an optional `corrected_in`; `engine-document record-correction` writes it and `MARK_CORRECTION` checks it.
- `guideline:members-and-grants` § Ratifying a Record, 4 states the rule, and `guardrail:ruling-conformance` asks whether each edit to a ratified Decision is a correction whose commit the mark names, or an altering change with the mark removed.
- Corrections already made to ratified Decisions are recorded in their marks.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
