---
decision_uuid: c7c91933-eecf-42f1-a713-415eb2d4257f
decision_slug: 2027-01-02-no-record-commit-message-or-pull-request-description-quotes-a-member
title: "No record, commit message or pull request description quotes a member"
record_schema_version: 1
scope: repository
decided_on: 2027-01-02
concerns: [documentation, privacy]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:37:25.787000Z"}
related_records:
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records"}
  - {record_kind: guideline, record_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661, record_title: "Session Conduct"}
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
  - {record_kind: decision, record_uuid: 307e4253-5e77-4779-b66a-3194b21e4ddf, record_title: "A ratification mark records the member and when they stated the approval in session, never a pull request"}
  - {record_kind: decision, record_uuid: 3d3f72f1-9e58-4272-b67e-ae91a665ce01, record_title: "No record carries an inline draft mark: what a Change adds is draft until its mark is in"}
  - {record_kind: decision, record_uuid: 03e14bfb-2f58-48d1-a694-7cc710f45e84, record_title: "No record cites a pull request, and a record not yet merged is cited by identity alone"}
---

# No record, commit message or pull request description quotes a member

## Challenge Statement

Sessions have put a member's own words in records, commit messages and pull request descriptions, quoting an approval or a ruling to show what was decided. A quote is a second statement of the ruling, beside the record that states it. It can narrow or drift from that record without either saying so, and it carries a person's words into text that may be published. The ratification Decision already keeps a member's words out of one place: a mark carries no `quote`. Nothing yet kept them out of the rest of a record, or out of a commit message or a pull request description.

## Decision

**No record, commit message or pull request description quotes a member.** It states the ruling in its own words and cites where it's recorded: the record and its mark's time.

The rule: `guideline:writing-records` § Every Record, and for commit messages and pull request descriptions, `guideline:session-conduct` § Finishing the Work.

## Rationale

A ruling has one statement, in the record the member's mark signs. Text elsewhere that needs the ruling points at that record and at the mark's time, which says when the member gave it. A quote adds nothing the record and its mark do not already hold. It can disagree with them, and it puts a person's words where only the ruling is needed.

This extends to every text what `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` settled for the mark. There, a brief quote of the approval was weighed and rejected, and `quote` is refused on every mark (`RATIFICATION_MARK`), for the same reasons. `decision:2027-01-02-a-ratification-mark-records-the-member-and-when-they-stated-it-never-a-pull-request` makes the mark's `stated_at` the record of when an approval was given in session. That time is the "when" this Decision's citation names. As with `decision:2027-01-02-no-record-carries-an-inline-draft-mark`, a fact the record and its mark already hold is stated once and cited, not copied beside each citation. And as with `decision:2026-12-16-no-record-cites-a-pull-request`, the citation names the record, never the place where it was proposed. Like `decision:2027-01-02-a-pull-request-description-carries-no-open-question`, it keeps a pull request description to settled, self-standing content: the ruling stated in the description's own words, with the record that holds it cited.

**No check is added.** A quote of a member looks like any quoted phrase, and a lint check cannot tell a member's words from a term, a title or a tool's output without knowing what the member said. A check that guesses would either pass quotes or refuse ordinary text.

**Gap meanwhile:** a quote is caught by review. A phrase a member has used can be listed in a repository's git-ignored forbidden-strings file, whose check refuses it in added lines, commit messages and descriptions, but only the phrases listed.

**When to revisit:** when a member's words are recorded somewhere a check can read, so that a quote of them can be matched reliably.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:writing-records` § Every Record states the rule for records. `guideline:session-conduct` § Finishing the Work states it for commit messages and pull request descriptions.
- A quote found in review is replaced by the ruling in the text's own words and a citation of the record that holds it, with its mark's time.
- The mark's refusal of `quote` stands as it is.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
