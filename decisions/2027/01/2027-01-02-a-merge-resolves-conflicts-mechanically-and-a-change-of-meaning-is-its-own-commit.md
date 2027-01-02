---
decision_uuid: dfea4f3f-0b11-4bcc-8f7d-ef790f119a5c
decision_slug: 2027-01-02-a-merge-resolves-conflicts-mechanically-and-a-change-of-meaning-is-its-own-commit
title: "A merge resolves conflicts mechanically, and a change of meaning is its own commit under a Change"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-02
concerns: [change-control]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
extends:
  - {document_kind: decision, document_uuid: 511680cb-1795-4e54-8462-2367c7ec75d7, document_title: "Merge commits count toward no Change"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, document_title: "Changes and Commits"}
---

# A merge resolves conflicts mechanically, and a change of meaning is its own commit under a Change

## Challenge Statement

`decision:2027-01-01-merge-commits-count-toward-no-change` credits a merge's own edits to no Change and bars from the merge an edit that changes meaning. It does not limit the merge to a mechanical resolution that adds nothing of its own, so a session resolving a conflict has no test for text the merge writes that belongs to neither side.

## Decision

1. **A merge resolves conflicts mechanically only.** It keeps the text each side wrote, combining them in the order and form the file requires, such as a list's order or a registry's rows, and adds nothing of its own.
2. **A change of meaning is part of a Change.** A resolution that would change what either side's text means is not made in the merge: the merge keeps both meanings as they stand, and the change is made in a commit of its own under the Change it belongs to.

The rule in full: `guideline:changes-and-commits` § Merges, Squashes and Rebases.

## Rationale

A merge counts toward no Change, so whatever it writes escapes every check that reads a Change's commits; only a purely mechanical resolution can safely go unclaimed. Putting a change of meaning in a commit under its Change keeps it where review, signing and the version index read it.

**When to revisit:** when a conflict arises that no mechanical resolution can settle without choosing between the two meanings.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- A session resolving a conflict keeps both sides' text and meaning; any edit it judges needed beyond that follows the merge as its own commit under a Change.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
