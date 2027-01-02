---
backlog_item_uuid: 4dcabb82-a81d-48df-a89e-d992b7ee11ca
backlog_item_slug: how-a-check-reading-the-default-branch-reports-it-missing
title: "How a check that reads the default branch reports a default branch it cannot find"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-02
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "Before another check reads the default branch's first-parent line, or when a run of lint on a clone without the default branch passes a source or a correction it should have refused"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: feeea0eb-b9fd-403a-b1a7-548b7d4ba42e, document_title: "A correction keeps a Change's signature, and the signature names the correcting commit"}
  - {document_kind: decision, document_uuid: e9c8197c-157c-4585-bd4a-95747c5a034d, document_title: "A source is sealed once it reaches the default branch, and is checked before by every check allowed to read it"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, document_title: "Changes and Commits"}
---

# How a check that reads the default branch reports a default branch it cannot find

## What

`SOURCE_UNEDITED` and `MARK_CORRECTION`'s refusal of a correction made after a Change merged both read when a file first reached the default branch (`sealing_commit` in `change_trailers/git.py`). When the default branch's ref does not resolve, that function answers that nothing has reached it, so every source reads as unsealed and every correction as made before its Change merged, and both checks pass. No standard says how a check that reads the default branch reports a default branch it cannot find.

## Why It Matters

A clone with neither the fetched default branch nor a local `main` passes an edited merged source and a correction made after its Change merged, with nothing said. The commit-range checks take the other course: `CHANGE_RANGE_UNRESOLVED` (`guideline:changes-and-commits` § The Checks) is always blocking when a revision is not here.

## Context to Resume

Found by the review battery's seventh run on the Change requests of 2027-01-02 (`guard-log/2027-01-02-1038-r10-reorder-01a2d5fc-2957-76af-879e-b64f5a40eb90.yaml`, guardrail decision-retrospective), reviewing the change that made `sealing_commit` raise `HistoryUnavailable` when git fails. A git failure now fails loud; only a branch that does not resolve still reads as "nothing has reached it". The pre-commit workflow once ran without `origin/HEAD` or a local default branch, fixed in the workflow since.

Options: refuse, as `CHANGE_RANGE_UNRESOLVED` does; report each source and correction as unchecked and let the rest of lint run; or keep reading a missing branch as one nothing has reached, said in the check's text.

**Gap meanwhile:** lint run where the default branch is fetched, as the hook and CI are, reads it correctly; elsewhere the two checks may pass what they should refuse.

## Intended Shape

A rule in `guideline:changes-and-commits` § The Checks on how a check that reads the default branch reports it missing, and `sealing_commit` and its two callers following it, with tests.
