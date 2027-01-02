---
change_uuid: 01a2d42b-c938-720b-aea1-145c59de511f
change_slug: a-source-is-sealed-once-it-reaches-the-default-branch
title: "A source is sealed once it reaches the default branch, and is checked in full before"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing, privacy]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: e9c8197c-157c-4585-bd4a-95747c5a034d, effect: added}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T02:03:14.082000Z"}
---

# A source is sealed once it reaches the default branch, and is checked in full before

## Change

Adds `decision:2027-01-02-a-source-is-sealed-once-it-reaches-the-default-branch-and-is-checked-in-full-before`, unratified, revising point 3 of `decision:2027-01-01-the-kernel-declares-the-source-kind-and-a-fact-cites-only-sources`. `SOURCE_UNEDITED` (`lint/source_checks.py`) now compares a source with the text it held when it first reached the default branch's first-parent line, read with `git log --first-parent --diff-merges=first-parent`, and leaves a source on an unmerged branch free to be edited. `artifact-types/registry.md` § Source and the kind's comment in `document-kinds.yaml` say so, and that no check skips a source's received text; the open item on skipping prose checks leaves `backlog:source-documents` and the registry's list. Tests (`tests/test_sources.py`): a source edited on an unmerged branch passes; once merged it is compared with the text it merged with, so an edit before the merge passes and one after is reported; a source committed on the default branch and then edited is still reported.

## Rationale

The maintainer ruled that privacy must hold, that a source's text does not change once merged to the default branch, and that it is fully linted and checked before that merge. The Decision's text waits for the maintainer's approval.

## Consequences

A source saved with a fault can be fixed on its branch; once merged it is sealed as before. A source whose received text fails a check must be fixed, or saved without the failing part, before it merges.
