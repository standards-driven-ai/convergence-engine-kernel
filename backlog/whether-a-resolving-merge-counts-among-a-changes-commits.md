---
backlog_item_uuid: a39d1c9e-92ec-4f91-9270-3fd7757bee43
backlog_item_slug: whether-a-resolving-merge-counts-among-a-changes-commits
title: "Whether a resolving merge counts among a Change's commits"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-01
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A member rules on it, or a merge naming several Changes leaves a document one of them covers uncredited"
concerns: [change-control]
discovered_by_document: {document_kind: change, document_uuid: 01a2cf16-4356-742d-b41f-afacdb0196b1, document_title: "Main's experiment subject and backlog items are brought to the document shapes"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, document_title: "Changes and Commits"}
---

# Whether a resolving merge counts among a Change's commits

## What

A rule for `CHANGE_DOCUMENTS_IN_COMMITS`: whether the paths a resolving merge changes count among the commits of the Changes it names. Today the version index the check reads credits each path a resolving merge resolved to each Change the merge names whose own commits touched that path (`versions/index.py` `resolution_rows`, `versions/merge_resolutions.py`); a resolved path no named Change's commits touched is credited to none of them, though the merge names those Changes (`guideline:changes-and-commits` § Merges, Squashes and Rebases), and nothing in the guideline says so.

## Why It Matters

A Change whose documents changed only where a resolving merge took the other side's text cannot list them without the check finding a document its commits never touch, and a reader of the Change is not told the merge changed them. The merge `change:main-merges-into-change-support` records met this: its Change lists only what its own commits change.

## Context to Resume

Found during: `change:main-merges-into-change-support`, whose merge met it.

- § The Checks defines the check as "its commits touch a document it does not declare" without saying whether a resolving merge is among "its commits".
- A version counts a resolving merge's named Changes on the same rows (`decision:2026-12-31-a-documents-version-is-each-state-that-reaches-the-default-branch-and-only-merge-commits-land`, which rejected leaving them out), so the check and the version agree today.
- Options: keep the current rule and state it in § The Checks; or credit every resolved path to every Change the merge names, for the version and the check alike.

## Intended Shape

1. The chosen rule is stated in `guideline:changes-and-commits` § The Checks, in the `CHANGE_DOCUMENTS_IN_COMMITS` row.
2. The check follows it, with a test for a merge naming one Change and one naming several.
