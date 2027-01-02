---
decision_uuid: 511680cb-1795-4e54-8462-2367c7ec75d7
decision_slug: 2027-01-01-merge-commits-count-toward-no-change
title: "Merge commits count toward no Change"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2027-01-01
concerns: [change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:42:37Z"}
revises:
  - {document_kind: decision, document_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, document_title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them", part: "Decision, the bullet on merge commits"}
  - {document_kind: decision, document_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, document_title: "Each commit names its one Change by trailer, chosen by a fixed rule", part: "Decision, the bullet on merges"}
  - {document_kind: decision, document_uuid: fcee6b00-3492-493a-bb92-6bc199cbabe5, document_title: "The context tool follows files to the Changes that made them, and answers many subjects in one normalized call", part: "Decision, a merge's paths in the bullet on the history the index holds"}
  - {document_kind: decision, document_uuid: c0157cdc-8a73-4a9c-bd8c-a1483271f63b, document_title: "A Change shows the sections it altered, and a Decision a pull request adds names each part it changes", part: "Decision, point 3, the lines a merge resolved"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", part: "Decision, point 2, the Changes a merge that resolved conflicts adds to a version"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, document_title: "Changes and Commits"}
---

# Merge commits count toward no Change

## Challenge Statement

A merge that resolved conflicts carried the trailer of each Change whose commits touched a path it resolved, and the version it made listed those Changes for each document it resolved (`decision:2026-12-31-a-documents-version-is-each-state-that-reaches-the-default-branch-and-only-merge-commits-land` § Decision, 2). The merge's own edits were credited only where a named Change's commits had touched the same path: a resolved path no named Change touched was credited to none of them, though the merge named them, so `CHANGE_DOCUMENTS_IN_COMMITS` and the version read one set of rows while the merge's trailers claimed another, and nothing in the standards said which was right. A merge of the default branch into a long-lived pull request names every Change either side touched in a resolved path, 39 on the kernel's own branch, and keeping the hook, the repair, the range checks, the version index and the context tool agreeing on that list takes a reading of each merge's resolution in every one of them.

## Decision

1. **A merge commit counts toward no Change.** No merge carries a `Change-UUID` trailer, whether git merged it cleanly or it resolved conflicts, and no Change counts a merge among its commits: no tool reads a merge for a Change's paths, documents, sections or versions (`guideline:changes-and-commits` § Merges, Squashes and Rebases).
2. **A merge's own edits belong to no Change.** The text a merge writes while resolving a conflict is credited to no Change, on either side. A resolution keeps the meaning each side gave its text; an edit that changes meaning is made in a later commit under a Change that covers the document, never in the merge.
3. **A version is still each state that reaches the default branch.** It lists the Changes whose own commits made its text; a merge adds none. A state whose text differs only by what a merge resolved is a version that lists no Change for it, and makes no citation out of date (`guideline:versioning` § A Document's Number).
4. **A trailer on a merge is refused when it is made and ignored after.** The `commit-msg` hook refuses a merge whose message names a Change. A merge already made that carries one, such as a pushed merge made under the earlier rule, names nothing: no check reports it and no tool credits it.

## Rationale

A merge is how work joins, not work a Change asked for. Each Change's commits already say what it did; a merge that resolves a conflict only reconciles them, and where the reconciling is plain (both sides kept, a list merged, a number taken from one side) nothing is lost by crediting it to no one. Where it is not plain, the edit is a change in its own right, and making it in a later commit under a Change gives it what every other change has: a record of why, a declared effect, a version that can put citations out of date. Against naming the resolved Changes, this removes a rule every tool had to reapply in the same way, and the disagreement between the trailers a merge carried and the rows the checks read. Against naming every Change on every resolved path, it keeps a Change from being credited with text its own commits never wrote.

Refusing a trailer at the hook stops a new merge from claiming a relationship the rule denies, at the one moment the message can still be changed without rewriting history. Ignoring it afterwards follows from the same point: a pushed commit is never rewritten (`guideline:changes-and-commits` § Repairing Commits Made Without the Hook), so a finding on a merge made under the earlier rule could never be cleared, while a trailer every tool ignores misleads only a reader of the raw log.

**When to revisit:** if resolutions that change meaning are found left in merges rather than made under a Change, which would call for a check that compares a merge's resolution with its sides; or if a host's merge method starts writing `Change-UUID` trailers on merges it makes.

## Options Considered

### A merge counts toward no Change (chosen)

No merge carries a trailer; a merge's own edits belong to no Change; an edit that changes meaning is made in a later commit under a Change.

**Advantages**

- One rule for every merge, clean or resolving, with no reading of what a merge resolved in the hook, the repair, the checks, the version index or the context tool.
- A Change is credited only with text its own commits wrote, so its record and its commits agree without an exception for merges.
- An edit that changes meaning goes through a Change, with its reason, its effect and its version, rather than hiding inside a merge.

**Disadvantages**

- A resolution that changes meaning but is left in the merge is credited to no one, and, with no altering Change in its version, leaves the citations of the document marked current. Only the author's care, and review, keep such edits out of merges.
- A version made only by a resolution lists no Change, so a reader sees a new state with no record of why.

### A resolving merge names the Changes it resolves

A clean merge carries no trailer; a merge that resolved conflicts carries the trailer of each Change whose commits touched a path it resolved, and each version it makes lists those Changes for the documents they touched.

**Advantages**

- A resolution is credited to the Changes whose text it rewrote, so a version made by one still lists Changes and their effects.

**Disadvantages**

- A resolved path no named Change touched is credited to none of them, though the merge names them, so the trailers and the rows disagree.
- Every tool must read each merge's resolution the same way, and a merge of the default branch into a long-lived pull request names dozens of Changes.

### Every resolved path goes to every Change the merge names

A resolving merge names the Changes it resolves, and each path it resolved counts among every such Change's commits, for the version and `CHANGE_DOCUMENTS_IN_COMMITS` alike.

**Advantages**

- The trailers and the rows agree: whatever the merge names, it credits.

**Disadvantages**

- Each named Change must declare every document the merge resolved, including those its own commits never touched, so a Change's record grows with what other work it met.

### A trailer on a merge is refused everywhere

The hook and the range checks both refuse a merge that names a Change.

**Advantages**

- No commit in a range carries a trailer the rule denies, so the raw log never misleads.

**Disadvantages**

- A pushed merge made under the earlier rule carries trailers and cannot be rewritten, so its range would fail the check with no way to clear it.

## Consequences

- `guideline:changes-and-commits` § Merges, Squashes and Rebases, § Repairing Commits Made Without the Hook and § The Checks, `guideline:versioning` § A Document's Number, `guideline:finding-context` § What the Tool Reads and `registry:configuration-keys` state the rule.
- The `commit-msg` hook adds no trailer to a merge and refuses one a merge names; `add-missing-change-trailers` leaves every merge alone; `CHANGE_COMMIT_TRAILED` and `CHANGE_TRAILER_RESOLVES` read no trailer on a merge; `CHANGED_PART_BACKED` counts no merge as a correcting commit.
- The version index no longer reads what a merge resolved and stores no resolutions, so its format rises; `task versions -- parts` gives a merge no part. The context tool leaves merges out of the commits it follows to their Changes and of the sections each commit altered, and its index is read again.
- `backlog:whether-a-resolving-merge-counts-among-a-changes-commits` is retired: no merge counts among a Change's commits.
- Merges already made keep their trailers, which every tool now ignores.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
