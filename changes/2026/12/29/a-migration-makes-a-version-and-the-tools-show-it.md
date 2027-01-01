---
change_uuid: 01a2c0dd-39b7-7323-b86c-3e7755135f78
change_slug: a-migration-makes-a-version-and-the-tools-show-it
title: "A migration makes a version, the version tool shows what a Change did to a record, and the context tool a part's last ratified text"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 875fee2e-6f2e-4302-8d8d-edeb83fe8f24, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, document_title: "Versioning", section: "A Document's Number", version: v1+0291ef}
  - {document_kind: guideline, document_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, document_title: "Finding Context", section: "Reading a Document at Several Versions", version: v1+720e4b}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A migration makes a version, the version tool shows what a Change did to a record, and the context tool a part's last ratified text

## Change

The version index counts a migration that changes a record as a version of it: a Change covering the record as `migrated` raises its number and is listed among its versions, and the since-cited view lists it among the Changes between. A migration merged in the same state as an altering Change of the record makes no second version, and a migration never makes a citation out of date. Before this, the index ignored `migrated` altogether.

`engine-versions diff RECORD CHANGE` gives the diff each commit of a Change made to a record's file, a migration's included, naming the Change by its UUID or the end of it (six characters at least); `--base` reads an unmerged pull request's range. `engine-context-retrieval read --ratified` gives a part's last ratified text, the section asked for or the whole file, as a diff to its latest text: read on the default branch's first-parent line, in the newest state where every Decision backing that part was ratified (`ratified_texts.py`). The unified diff both use moves to `versions/text_diffs.py`.

This Change adds the draft `decision:2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text`. The standards that describe the behaviour are altered under the Changes already altering them in this pull request: `change:a-change-names-its-request-and-recording-engine` (`guideline:versioning`, `registry:change-effects`), `change:records-leave-out-fields-that-hold-nothing` (`guideline:shapes-and-migrations`) and `change:the-context-tool-shows-a-living-record-since-cited` (`guideline:finding-context`).

## Rationale

The maintainer ruled that a migration which changes a record gives it a new version, and that a migration's diff be viewable with the version tool; and accepted that a part changed under a draft Decision stays draft until that Decision is ratified, with both the last ratified text and the latest text available from the tools. The version tool already holds which commits of each Change touched each record, so it answers what a Change did to one. The context tool reads texts and computes each part's standing from its backing Decisions, so it reads the last ratified text. A migration changes no meaning, so a citation stays current across it, as `guideline:versioning` § A Document's Number keeps staleness for alteration alone.

## Consequences

Once this pull request merges, every record its migrations rewrote reaches a new number; citations of the earlier numbers stay current. Tests cover a migration's version, one version for a migration and an alteration merged together, separate versions for migrations merged apart, `diff` by UUID and by tag over each merge method, a Change that never touched the record, an unmerged range with `--base`, and `read --ratified` for a revised part, a heading under it, an untouched part, the whole standard, a part added since, a draft and an unbacked standard.
