---
change_uuid: 01a2d5d3-ec47-7345-9c13-cf1c2f153d85
change_slug: no-quote-of-a-member
title: "No record, commit message or pull request description quotes a member"
record_schema_version: 1
scope: repository
concerns: [documentation, privacy]
changed_paths: [decisions/2027/01/2027-01-02-no-record-commit-message-or-pull-request-description-quotes-a-member.md, decisions/registry.md, guidelines/writing-records.md, guidelines/session-conduct.md]
---

# No record, commit message or pull request description quotes a member

## Change

`decision:2027-01-02-no-record-commit-message-or-pull-request-description-quotes-a-member` is added and ratified. `guideline:writing-records` § Every Record states the rule for records, and `guideline:session-conduct` § Finishing the Work states it for commit messages and pull request descriptions.

## Rationale

The maintainer approved the ruling: no record, commit message or pull request description quotes a member, and each states the ruling in its own words and cites the record that holds it, with its mark's time. The Decision records the ruling and how it extends the mark's refusal of `quote` to every text. No check is added, because none could tell a member's words from other quoted text reliably; the Decision states the gap.

## Governing Standards

- `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`: a mark carries no `quote`, the rule this one extends.
- `decision:2027-01-02-a-ratification-mark-records-the-member-and-when-they-stated-it-never-a-pull-request`: the mark's `stated_at` is the time a citation names.
- `guideline:members-and-grants` § Ratifying a Record: the Decision is marked in the change that adds it.

## Consequences

- A session writes a ruling in its own words and cites its record and mark's time, in records, commit messages and descriptions alike.
- A quote is caught by review, and, for phrases listed in a repository's git-ignored forbidden-strings file, by that check.
