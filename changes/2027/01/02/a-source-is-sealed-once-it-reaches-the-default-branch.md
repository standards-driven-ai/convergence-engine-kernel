---
change_uuid: 01a2d42b-c938-720b-aea1-145c59de511f
change_slug: a-source-is-sealed-once-it-reaches-the-default-branch
title: "A source is sealed once it reaches the default branch, and is checked before by every check allowed to read it"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing, privacy]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: e9c8197c-157c-4585-bd4a-95747c5a034d, effect: added}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, effect: altered}, {document_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, effect: altered}, {document_uuid: a14d5ab1-08d5-4dac-bd63-8e286f2485a5, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
---

# A source is sealed once it reaches the default branch, and is checked before by every check allowed to read it

## Change

Adds `decision:2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-before-by-every-check-allowed-to-read-it`, unratified, revising point 3 of `decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources`. `SOURCE_UNEDITED` (`lint/source_checks.py`) now compares a source with the text it held when it first reached the default branch's first-parent line, read with `git log --first-parent --diff-merges=first-parent`, and leaves a source on an unmerged branch free to be edited. `artifact-types/registry.md` § Source and the kind's comment in `document-kinds.yaml` say so, and that a source is checked before it merges by every check allowed to read it: code checks always read its received text, and a check run by a model reads a workspace source only where that model is cleared for the workspace's private information; the open item on skipping prose checks leaves `backlog:source-documents` and the registry's list. `guideline:review-battery` § Battery Modes says the same of closed questions and review agents over a workspace source: no model is cleared until a clearance is recorded, which `backlog:a-workspace-owner-clears-models-for-its-private-information` adds, citing this Decision; the working session is not a check; and a withheld item over a workspace source goes to no review agent whose model is not cleared, in the hybrid mode and for a standard module's closed questions alike. Tests (`tests/test_sources.py`): a source edited on an unmerged branch passes; once merged it is compared with the text it merged with, so an edit before the merge passes and one after is reported; a source committed on the default branch and then edited is still reported.

## Rationale

The maintainer ruled that privacy must hold, that a source's text does not change once merged to the default branch, and that it is checked before that merge; a later ruling, point 2 of the Decision, limited a check run by a model to a workspace source its model is cleared to read.

## Consequences

A source saved with a fault can be fixed on its branch; once merged it is sealed as before. A source whose received text fails a check must be fixed, or saved without the failing part, before it merges.
