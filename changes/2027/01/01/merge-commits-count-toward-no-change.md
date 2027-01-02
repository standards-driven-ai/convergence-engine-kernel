---
change_uuid: 01a2d30e-a386-739a-97d9-f21b162e79fd
change_slug: merge-commits-count-toward-no-change
title: "Merge commits count toward no Change"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 511680cb-1795-4e54-8462-2367c7ec75d7, effect: added}, {document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, effect: altered}, {document_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, effect: altered}, {document_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, effect: altered}, {document_uuid: 19bc8e43-66df-4e1a-b870-5a64572d3074, effect: altered}, {document_uuid: a39d1c9e-92ec-4f91-9270-3fd7757bee43, effect: retired}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T02:03:14.082000Z"}
---

# Merge commits count toward no Change

## Change

Adds `decision:2027-01-01-merge-commits-count-toward-no-change`: no merge carries a `Change-UUID` trailer, clean or resolving; a merge's own edits belong to no Change, and an edit that changes meaning is made in a later commit under a Change; a version is still each state that reaches the default branch, and a merge adds no Change to it. It revises the merge rules of five earlier Decisions, which its header names. `guideline:changes-and-commits`, in its opening and in § Which Change a Commit Belongs To, § Merges, Squashes and Rebases, § Repairing Commits Made Without the Hook and § The Checks, `guideline:versioning` § A Document's Number, `guideline:finding-context` § What the Tool Reads and `registry:configuration-keys` § .engine-lint.yaml state it, and `backlog:whether-a-resolving-merge-counts-among-a-changes-commits` is retired.

- **The hook.** `engine-document add-change-trailer` adds no trailer to a merge, even with a Change selected, and refuses a merge whose message names one.
- **The repair.** `add-missing-change-trailers` leaves every merge alone.
- **The range checks.** `CHANGE_COMMIT_TRAILED` and `CHANGE_TRAILER_RESOLVES` do not judge a merge, so a trailer on a merge already made names nothing and fails nothing; `CHANGED_PART_BACKED` never counts a merge as a correcting commit. `CHANGE_HAS_COMMITS`, `CHANGE_DOCUMENTS_IN_COMMITS`, `check-changes`, `write-changed-paths`, the assumption trailers and the `pre-push` hook already read no merge among a Change's commits, and still do.
- **The version index.** It no longer reads what a merge resolved: the resolutions table, the rows it fed into each version and the declarations of earlier Changes a merge named are gone, and its format rises to 7. `task versions -- parts` gives a merge no part.
- **The context tool.** It leaves merges out of the commits it follows to their Changes and of the sections each commit altered, so a merge is neither credited to a Change nor grouped with the commits that name none; its index format rises to 9, so history is read again. The reading of a merge's combined patch is removed with it.
- **Removed.** `change_trailers/merges.py`, `versions/merge_resolutions.py` and `versions.history`'s reading of merges that carry trailers, of git's own merge of two commits and of the trees between them, which served only the old rule.

Tests: the hook leaving a clean and a resolving merge without a trailer, with a Change selected, and refusing either when it names one (`tests/test_change_trailers.py`); the repair leaving a resolving merge alone; the range checks passing a resolving merge that names nothing, a merge naming an open Change, a Change record that is not here, or no UUID at all, and a clean merge naming one, beside an ordinary commit naming no Change record still reported; the version index listing only the Changes whose own commits made a version, under a merge of the default branch into a request, a resolving merge onto the line, a merge's own edit making a version that lists no Change and alters nothing, the range index, `parts` and `list` (`tests/test_versions.py`); the context tool holding no row for a merge and counting it with no commit that names no Change (`tests/test_context_changes.py`); a merge's combined patch read as no file (`tests/test_section_alterations.py`); and a merge's own edit under a correcting Change's trailer still needing a Decision (`tests/test_part_backing.py`).

## Rationale

The maintainer ruled that merge commits count toward no Change: a merge is a way of joining work, not part of a Change, and needs no relationship to one. Whether a trailer on a merge is refused or ignored was not part of the ruling: the Decision refuses it at the hook, where it can still be removed, and ignores it after, since pushed merges on this branch carry trailers under the earlier rule and a pushed commit is never rewritten. Writing Documents § Decisions was applied, and the earlier Decisions are revised by a later one as `artifact-types/registry.md` § Decision requires of a sealed Decision.

## Consequences

Nothing needs to read what a merge resolved any more. A resolution that changes meaning, if left in a merge, is credited to no one and puts no citation out of date, so such an edit is made under a Change instead. The two merges on this branch that carry trailers keep them, and every tool ignores them.
