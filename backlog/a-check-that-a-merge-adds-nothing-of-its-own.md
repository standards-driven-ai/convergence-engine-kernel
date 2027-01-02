---
backlog_item_uuid: 7e36a810-14b6-401b-a822-f57fa8671ac8
backlog_item_slug: a-check-that-a-merge-adds-nothing-of-its-own
title: "A check that a merge adds nothing of its own"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-02
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "The first merge found to carry text neither side wrote, or changes_required switched on in a further repository"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: dfea4f3f-0b11-4bcc-8f7d-ef790f119a5c, document_title: "A merge resolves conflicts mechanically, and a change of meaning is its own commit under a Change"}
---

# A check that a merge adds nothing of its own

## What

`decision:2027-01-02-a-merge-resolves-conflicts-mechanically-and-a-change-of-meaning-is-its-own-commit` limits a merge to a mechanical resolution that adds nothing of its own. No check confirms it: whether a merge added nothing can be read from git, since every line of the merged result should come from one of its parents.

## Why It Matters

A merge counts toward no Change, so text it writes escapes every check that reads a Change's commits. Until a check reads a merge's own additions, the rule holds only as far as the session resolving the conflict and its reviewers keep it.

## Context to Resume

Found by the review battery on the merge Decision, 2027-01-02, which asked that the deferred check be recorded with a trigger.

**Gap meanwhile:** review is the only guard on a merge's own text.

## Intended Shape

A commit check that, for each merge on the branch, compares the merged result of each conflicted file with its parents and reports a line neither parent holds, naming the merge and the file; a purely mechanical resolution, such as both sides kept or a list merged, passes.
