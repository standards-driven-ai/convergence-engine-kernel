---
change_uuid: 01a2bea3-413f-73e8-9154-8faa49176e82
change_slug: a-change-shows-the-sections-it-altered
title: "A Change shows the sections it altered, and a new Decision names each part it changes"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records, change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: c0157cdc-8a73-4a9c-bd8c-a1483271f63b, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, document_title: "Changes and Commits", section: "The Checks", version: v1+957424}
  - {document_kind: guideline, document_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, document_title: "Finding Context", section: "What the Tool Reads", version: v1+720e4b}
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A Change shows the sections it altered, and a new Decision names each part it changes

## Change

`engine-lint commits` gains `CHANGED_PART_BACKED`: where a standard's header names a Decision the range adds, every part of it the range adds, changes, moves or retitles is named in `backs_section` on such a Decision's entry, by its heading or one above it; a removed part is answered for by the part above it, and a removed top-level part or a changed opening by a new Decision backing the standard whole. The context tool's index gains the sections each commit altered in a Markdown file (`section_alterations`, `context_retrieval/commit_sections`), shown by `show` and `gather` where a Change is shown, and, for a living record, each section with the Changes that altered it; the index's format number rises. The derivation finds a line's section from where the file's headings begin rather than working one out for every line, and reads file texts a run of commits at a time, so its memory stays flat however long the history; `task benchmark-sections` times it on a synthetic history of thousands of commits to large standards (`benchmarks/sections_at_scale.py`). The draft Decision `decision:2026-12-28-a-change-shows-the-sections-it-altered-and-a-new-decision-names-them` is added here.

A correction needs no Decision: a top-level part that every commit of the range changed under Changes recording the standard as `corrected` is exempt, read from each commit's own diff only for a standard with an unnamed part, and failing closed for a commit naming no Change or any altering one; a merge counts only for the parts it changed against every parent, so a correction a clean merge brings in stays a correction.

## Rationale

The request asked that a standard say which of its sections each Decision governs, checked in the pull request that adds the Decision, and that a reader tell from a Change which sections of a standard it altered, derived in the context tool with nothing new written into Change records. The check reads the same range as the other range checks; the derivation maps each commit's patch to the headings of the file on each side, and was tested against this pull request's own commits before it was kept.

## Consequences

Run over this pull request, the check reports sixteen parts of five standards that existed before it, besides the part of `guideline:finding-context` this Decision is named for; they are resolved before it merges. An existing context index is rebuilt on its next refresh. `guideline:changes-and-commits` § The Checks and `guideline:finding-context` § What the Tool Reads state the check and the derivation, under the Changes in this pull request that already add or alter them.
