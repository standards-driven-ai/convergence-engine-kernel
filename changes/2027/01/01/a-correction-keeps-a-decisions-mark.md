---
change_uuid: 01a2cf00-708e-7604-a181-2d8f4858c4f1
change_slug: a-correction-keeps-a-decisions-mark
title: "A correction keeps a Decision's mark, and the mark names the correcting commit"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records, change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: bc1d560e-067f-4d00-a869-ad10bf354ee5, effect: added}, {document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, effect: altered}, {document_uuid: 2c0d51a4-de8f-4b11-889c-af78319d8e52, effect: altered}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: e55798d0-ebf2-4e66-8306-81cddfd8279b, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T02:03:14.082000Z"}
---

# A correction keeps a Decision's mark, and the mark names the correcting commit

## Change

Adds `decision:2027-01-01-a-correction-keeps-a-decisions-mark-and-the-mark-names-the-correcting-commit` and the rule it backs, `guideline:members-and-grants` § Ratifying a Record, 4: an edit to a ratified document that review requires and that changes no ruling, made under a Change covering it as `corrected`, keeps the mark, which names the correcting commit in `corrected_in`; an edit under an altering Change clears the mark, to be ratified again over the new text. An edit under a Change covering the document as `migrated` keeps the mark and is not named in `corrected_in` (the Decision's fifth point). `guardrail:ruling-conformance` asks it of every edited ratified Decision, and its reviewer, `agent-definition:guard-ruling-conformance`, is rewritten by `engine-review write-reviewers` and installed.

- **The field.** The mark takes an optional `corrected_in` (`artifact-types/registry.md` § Decision), a list of distinct full commit hashes (`RATIFIED_CORRECTIONS_FIELD`); `RATIFICATION_MARK` checks its shape.
- **The tool.** `engine-document record-correction PATH --commit …` adds a commit to the mark, and refuses an unmarked document, an unknown commit, one already named, and one that is not a correction.
- **The check.** `MARK_CORRECTION` (`lint/mark_corrections.py`) reports a named commit that is not in the history, did not change the document, does not name exactly one Change by trailer, or whose Change does not cover the document as `corrected` alone.

Tests (`tests/test_mark_corrections.py`): the field's shape, a list named twice, short or capital hashes refused; a correction under a correcting Change accepted, and an altering Change, one both correcting and altering, one correcting another document, a commit that left the document alone, none or two trailers and a Change with no record refused; the lint check passing a recorded correction, reporting an altering commit and one outside the history, and its check being one the lint configuration knows, without which a finding crashed lint where it filters by severity (`tests/test_standards_and_configuration.py` asks it of every check a module reports); the tool adding one and then a second correction, and refusing an altering commit without touching the document, an unmarked document, a repeat and an unknown commit.

## Rationale

The maintainer ruled that a correction the review battery requires, changing no ruling, keeps the Decision's mark with the correcting commit named in it, and that a change of meaning clears the mark and returns to the member; a later ruling added that a migrating edit keeps the mark unnamed, since the migration's Change already names each document it reshapes; the guardrails read the rule from a Decision. Writing Documents § Decisions was applied.

## Consequences

Review fixes that change no ruling no longer send a ratified Decision back to the member. A Change's effect on each document it covers now also decides whether an edited Decision keeps its mark.
