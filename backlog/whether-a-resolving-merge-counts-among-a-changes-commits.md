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
cites_guidelines:
  - {document_kind: guideline, document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, document_title: "Changes and Commits"}
---

# Whether a resolving merge counts among a Change's commits

## What

A rule for `CHANGE_DOCUMENTS_IN_COMMITS`: whether the paths a resolving merge changes count among the commits of the Changes it names. Today `change_trailers/commit_checks.py` credits a merge's paths to a Change only when the merge names that Change alone, so a merge that names several, as a resolving merge does (`guideline:changes-and-commits` § Merges, Squashes and Rebases), credits its paths to none of them, and nothing in the guideline says so.

## Why It Matters

A Change whose documents changed only in a resolving merge cannot list them without the check finding a document its commits never touch, and a reader of the Change is not told the merge changed them. The merge of origin/main into kernel #17 met this: its Change lists only what its own commits change.

## Context to Resume

Found during: the review battery's runs over kernel #17 (decision-retrospective, run 1 V1 and run 2).

- § The Checks defines the check as "its commits touch a document it does not declare" without saying whether a resolving merge is among "its commits".
- Options: a merge credits its paths to every Change it names; to none, as now, stated in § The Checks; or to the Change whose commits touched each resolved path.

## Intended Shape

1. The chosen rule is stated in `guideline:changes-and-commits` § The Checks, in the `CHANGE_DOCUMENTS_IN_COMMITS` row.
2. The check follows it, with a test for a merge naming one Change and one naming several.
