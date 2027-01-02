---
decision_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a
decision_slug: 2026-12-31-a-documents-version-is-each-state-that-reaches-the-default-branch-and-only-merge-commits-land
title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z", corrected_in: [70cdb5930908dc18830be8b18d5939f516351ac1, 2b6e034d35ae6f7e992346900275184fff070901]}
revises:
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release", section: Decision}
  - {document_kind: decision, document_uuid: f0316a5d-1714-4799-96db-491c2562ff5b, document_title: "The kernel keeps a local version index, and every clone turns on git's changed-path filters", section: Decision}
---

# A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint

## Challenge Statement

A document's number was 1 plus the Changes that altered it, and a pull request could hold only one Change altering a given document: two folded into one (`decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages` § Decision). The fold kept a number counted from Change records alone equal to the count of merges, and kept two numbers from naming one state. Neither reason holds now. Every number is read from the default branch's first-parent line, and a document added by one Change and altered by another in one pull request got a `v1` that named no state.

The fold widened Changes. On a kernel branch of 30 Changes, 14 took part in a fold, and one Change held 44 commits on about a dozen subjects because it was first to alter two central documents. Since migrations make versions, 104 documents of that branch had two version-making Changes, which the fold cannot allow. Which Change made which part of a document was already read from the commits, by section.

Three more facts bear on the same rules. Under a rebase merge, a version held part of its Change: the first commit's edit only. 72 of that branch's 296 commits failed lint on their own tree. Where squash merging is on, the default branch keeps no commit that says which Change made which part.

## Decision

1. **The fold is removed.** Several Changes may alter one document in one pull request; each keeps its own scope (`guideline:versioning` § A Document's Number).
2. **A version is a state of the document that reached the default branch**: each first-parent commit that changed the document's text. Under a merge commit that is the merge's result, so a merged pull request raises a document's number at most once. Each version names one text and lists the Changes whose commits made it, each with its effect; a correction makes a version too. A merge that resolved conflicts made part of that text, so the version also lists, for each document it resolved, the Changes its trailers name whose commits touched that document, with their effects, beside the Changes the merged commits bring. A clean merge names none.
3. **A citation is out of date only when a later version holds a Change that altered the document.** A migration's version, or a correction's, never makes one out of date.
4. **Where squash merging is on, each Change stores the sections its commits altered** (`changed_sections`), so which Change made which part of a version survives the squash (`guideline:changes-and-commits` § Squash Merging).
5. **Pull requests land only by merge commit**, or by squash where squash merging is on. A rebase merge, a fast-forward and a direct push are unsupported and refused, checked on the default branch (`CHANGE_LANDED_BY_MERGE`; `guideline:changes-and-commits` § Merge Policy). A setting for linear history is a backlog item.
6. **Only a pull request's final commit must pass lint** (`guideline:changes-and-commits` § Commits That Fail Lint on Their Own Tree). A narrow exception for migrating commits is built when a second pull request shows a like share of failing commits.
7. **Pull request #17's folded work is left as it is.** Its commits are pushed and name the Changes that carried them, and those Changes list what they carry.
8. **A change to what a number counts is applied at each repository's pin move**, by renumbering its citations; this change's step is `engine-migrate --renumber-citations`.

This revises `decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages` § Decision on the number and the fold, and `decision:2026-12-08-the-kernel-keeps-a-local-version-index` § Decision on counting Changes, not commits.

## Rationale

A number that names one text in every case is worth more than a number that also hints at meaning. Counting states gives that under every merge method, with no rule about which Changes count and no special case for a document made before Change records. What a number no longer shows at a glance, whether meaning moved, the tools show beside it: `list` marks each version that altered the document, and `stale` judges a citation by alteration alone. So a typo fix raises a number and costs a reader nothing: the citation stays current, and the version is marked as keeping its meaning.

Removing the fold returns each Change to the scope of its own work, which is what a Change record exists to state. The version a set of Changes makes lists them all, and the part each made is read from its commits, or from what it stored where a squash dropped them. A merge that resolves a conflict rewrites text that the Changes it names wrote, so leaving them out would hide who made part of the version; listing them, with their declared effects, keeps the list true to the commits that made the text. A Change merged earlier is then listed in two versions, and where it altered the document the later version counts as altered too.

Landing only by merge commit keeps one version per merged pull request and keeps every tree on the first-parent line a merged head that passed. A rebase merge or a fast-forward would put each commit on the line: more versions, some holding part of a Change, and failing trees where a fault is searched. Since the count stays true either way, linear history can be supported later behind a setting, with its costs stated.

Failing commits come from one commit naming one Change while the working directory holds the work of several, not from the fold. Linting each commit's own tree would refuse commits no order can make pass, so the head is the gate.

**When to revisit:** when a repository needs linear history (the backlog item's trigger); when a second pull request shows a like share of failing commits; or if versions made only by corrections become so common that readers need numbers that count meaning again.

## Options Considered

### Every state that reached the default branch, merge commits only (chosen)

Each first-parent commit that changed a document's text is a version, listing the Changes whose commits made it; pull requests land by merge commit.

**Advantages**

- Each number names exactly one text, with no rule about which Changes count and no case left over (the `added` beside `altered` case included).
- Changes keep their own scope: no Change widens because it touched a shared document first.
- A migration and a correction need no exception: each makes a state, and neither makes a citation out of date.
- No Change record is needed to count, so history before Change records is numbered like any other.

**Disadvantages**

- A number shows order and nothing about meaning: a typo fix raises it, which reverses "a correction raises nothing".
- More versions are listed, and each rewrite of a pending citation makes a version of the citing document.
- The count would differ under a rebase merge, which is why it is refused.

### Leave a resolving merge's Changes out of the version

A version lists only the Changes named by the non-merge commits it brought; the Changes a conflict-resolving merge names by trailer are not listed.

**Advantages**

- Each Change appears in one version only, and no lookup of what the merge resolved is needed.

**Disadvantages**

- The text the merge rewrote is credited to no Change, so the list no longer says which Changes made the version, and a resolution that altered meaning can leave a citation marked current.

### Keep the fold

A document's number stays 1 plus its altering Changes, and two Changes altering one document in a pull request fold into one.

**Advantages**

- Nothing is rebuilt, and a number keeps counting changes of meaning.

**Disadvantages**

- It sets a Change's size by which Change touched a shared document first, most often on the central documents.
- It does not give one state a number in every case, and it cannot hold beside the ruling that a migration makes a version.

### Count landings that altered or migrated

A version is made by a landing that altered or migrated the document, not by one that only corrected it.

**Advantages**

- A number keeps some meaning.

**Disadvantages**

- A correction then changes the text under a number with no version of its own, so one number names two texts.

### Allow rebase merges and fast-forwards behind a setting now

A setting, off by default, under which a pull request may land by rebase merge or fast-forward.

**Advantages**

- A group that keeps linear history can adopt the engines at once.

**Disadvantages**

- No repository needs it yet, and it puts failing trees and part-Change versions on the line where it is on.

### Lint each commit's own tree

The `pre-commit` hook lints the tree each commit holds, not the working directory.

**Advantages**

- Every commit of a pull request would pass on its own.

**Disadvantages**

- It refuses commits that no order can make pass while one commit names one Change.

## Consequences

- `guideline:versioning` § A Document's Number, § Citations, § The Index and § Old Release Lines, and `guideline:changes-and-commits` § Merge Policy, § Merges, Squashes and Rebases, § Squash Merging and § The Checks state the new rules, and § Commits That Fail Lint on Their Own Tree is added. `registry:change-effects`, `registry:configuration-keys` and `artifact-types/registry.md` § Change follow.
- The version index stores each document's states and the Changes that made each; its format rises, and its file is named by its format. `engine-versions list` shows each version and whether it altered the document, and `parts` which Change made which part. The index reads each merge that names Changes by trailer and stores what it resolved (`resolutions`). `check-changes` and `CHANGE_DOCUMENTS_IN_COMMITS` no longer report two Changes altering one document.
- `engine-lint commits --default-branch` gains `CHANGE_LANDED_BY_MERGE`. Where squash merging is on, `engine-document write-changed-paths` writes `changed_sections` and the range checks compare it.
- The kernel's own citations are renumbered by `engine-migrate --renumber-citations`. No official engine needs it: none has a merged Change or a versioned citation on its default branch.
- Two backlog items record what is triggered later: a setting for linear history, and the exception for migrating commits.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
