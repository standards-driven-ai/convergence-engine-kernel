---
change_uuid: 01a2d42b-c13f-716a-97bf-37ec2e06118c
change_slug: a-correction-keeps-a-changes-signature
title: "A correction keeps a Change's signature, and the signature names the correcting commit"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control, decision-records]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: feeea0eb-b9fd-403a-b1a7-548b7d4ba42e, effect: added}, {document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T03:13:07.424000Z", corrected_in: [6a61575fddc3f791ec6f9ce2d8e7e37969c5498d]}
---

# A correction keeps a Change's signature, and the signature names the correcting commit

## Change

Adds `decision:2027-01-02-a-correction-keeps-a-changes-signature-and-the-signature-names-the-correcting-commit`, unratified, extending the correction Decision to a member's signature on a Change, and states it in `guideline:members-and-grants` § Ratifying a Record, 4. `MARK_CORRECTION` and `engine-document record-correction` (`lint/mark_corrections.py`) accept a commit that changed a Change record under that record's own Change, made before the record reached the default branch, and refuse one made after it: a flaw found once a Change has merged is fixed in a new Change. Reading when a file first reached the default branch moves from the source check to `change_trailers/git.py` (`sealing_commit`), so both checks read it. Tests (`tests/test_mark_corrections.py`): such a commit is a correction; one under another Change is not; `record-correction` names it in a signed Change's `corrected_in`, lint then reports nothing, and an edit under another Change is refused; a correction made before the Change merged still holds after the merge, and one made after it is refused by `record-correction` and reported by lint.

## Rationale

The maintainer ruled that the correction rule also covers a member's signature on a Change. A Change's record belongs to its own Change, so the correcting commit names that Change. A later ruling, point 4 of the Decision, limited it to a Change not yet merged, since a commit naming a merged Change is refused by the commit checks. The Decision's text waits for the maintainer's approval.

## Consequences

A signed Change's account can be corrected, until it merges, without a new signature; after, a new Change carries the fix, and its signature lists each correcting commit. Whether an edit kept the account's meaning is left to review, since a Change record carries no effect for itself.
