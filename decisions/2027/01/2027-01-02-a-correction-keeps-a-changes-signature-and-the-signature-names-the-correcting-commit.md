---
decision_uuid: feeea0eb-b9fd-403a-b1a7-548b7d4ba42e
decision_slug: 2027-01-02-a-correction-keeps-a-changes-signature-and-the-signature-names-the-correcting-commit
title: "A correction keeps a Change's signature, and the signature names the correcting commit"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [change-control, decision-records]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
extends:
  - {document_kind: decision, document_uuid: bc1d560e-067f-4d00-a869-ad10bf354ee5, document_title: "A correction keeps a Decision's mark, and the mark names the correcting commit"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification"}
---

# A correction keeps a Change's signature, and the signature names the correcting commit

## Challenge Statement

`decision:2027-01-01-a-correction-keeps-a-decisions-mark-and-the-mark-names-the-correcting-commit` lets a ratified Decision's mark survive a correction, but says nothing of a member's signature on a Change. A signed Change whose account was badly worded could only keep its flaw or lose its signature and wait for the member to sign again, though nothing the member approved had changed.

## Decision

1. **A correction keeps the signature of a Change not yet merged.** An edit to a signed Change record, before it merges, that review requires and that keeps what it says was done and why, clarifying what was not well expressed, putting a more specific word or phrase in place of a vaguer one, or fixing a typo, leaves the signature in force.
2. **The signature names each correcting commit**, in `corrected_in`, as for a Decision's mark. The correcting commit is made under the Change itself; `engine-document record-correction` writes the commit and `MARK_CORRECTION` checks that each named commit changed the record and names that Change.
3. **Any other edit clears the signature.** An edit that changes what the Change did or why removes the signature, and the member signs the record again over its new text.
4. **A flaw found after a Change merges is fixed in a new Change.** The merged record is left as it is; `MARK_CORRECTION` and `record-correction` refuse a correcting commit made after the record reached the default branch.

The rule in full: `guideline:members-and-grants` § Ratifying a Record, 4.

## Rationale

What a member signs on a Change is its account of the work; a correction that leaves that account meaning what it meant leaves what they signed in force, and asking again spends their attention on nothing they decide. The Decision mark's rule already draws this line and already names each correcting commit, so the signature reuses it rather than adding a second mechanism. The correcting commit is made under the Change itself because a Change's record belongs to its own Change. That limits it to a Change not yet merged: a commit naming a merged Change is refused by `CHANGE_TRAILER_RESOLVES` (`guideline:changes-and-commits` § The Checks). A Decision's correction is told from an alteration by its Change's effect; a Change record carries no effect for itself, so lint can confirm only that the commit changed the record under its own Change, and whether the edit kept the account's meaning is left to review.

**When to revisit:** if a review finds a signature kept over an edit that changed what a Change did, which would call for a check of the edit beyond the commit's trailer.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- A signed Change's record may be corrected, until it merges, without a new signature; its signature lists each correcting commit. After it merges, a new Change carries the fix.
- `MARK_CORRECTION` accepts a Change record's own Change as the correcting commit's Change when the commit came before the record reached the default branch, and `record-correction` writes it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
