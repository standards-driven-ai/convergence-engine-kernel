---
decision_uuid: f0316a5d-1714-4799-96db-491c2562ff5b
decision_slug: 2026-12-08-the-kernel-keeps-a-local-version-index
title: "The kernel keeps a local version index, and every clone turns on git's changed-path filters"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [change-control, efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release"}
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# The kernel keeps a local version index, and every clone turns on git's changed-path filters

## Challenge Statement

A document's number and a citation's staleness are worked out from history, never written (`decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages`). At the planned rate of 1,000 merged requests a day, three documents changed and one Change record added per request, git alone does not answer fast enough. At 1,000,000 commits, listing a busy document's versions took 19.5 seconds with git alone and 3.9 to 4.2 seconds with git's changed-path filters, because git visits every commit; listing every version of every document took 81 seconds. Counting from the Change records in the working tree took 56 seconds. Git alone also answers wrongly: for one citation it counted 16,452 changes where 11,470 altered the document, since it cannot tell an altering Change from a correction. The changed-path filters are not on by default and a clone does not copy them.

A first index was broken seven ways by fault tests, three of them silently: in a shallow clone of 500 of 3,000 commits it exited normally with 356 of 374 documents wrong; a Change record edited after it merged counted again; and a request of two commits merged by rebase counted twice.

## Decision

- **One local index in the kernel**, kept in each clone's shared git directory so that every worktree uses the same one. It is a cache: never committed, deletable at any time, rebuilt from history alone, carrying its own format mark. It is not a manifest.
- **It counts Changes, not commits**: one count per Change and document, placed at the default-branch commit where the Change first appeared. A Change record edited after it merged, or a request merged by rebase, cannot count twice, and two Changes in one pull request fold together under any merge method.
- **It follows the fetched default branch along its first-parent line**, and so does every command that means "the default branch at a date".
- **It fails loudly.** It refuses a shallow clone. In a clone made without file contents it fetches what it needs in one request. One writer at a time; a damaged or older-format file is deleted and rebuilt. A question about an older commit is answered from the rows it has, never by a rebuild.
- **Its commands** give a document's number and versions, a result's out-of-date citations, the commit to read at, and the default branch at a date; with it, a pull request's check that each Change's declared documents and its commits agree, and a report of a Change and its commits disagreeing on the default branch.
- **Every check reads a range and the index**, never all history.
- **Every clone turns on git's commit-graph with changed-path filters** at session start, and keeps them written on each fetch.

The commands and the rules for using them: `guideline:versioning` § The Index.

## Rationale

The perspective is that working a version out has to be both correct and cheap, or people will write numbers into files again. Git alone is neither at the planned scale: its walks grow with history, and it cannot tell an altering Change from a correction, so staleness answered by git alone is wrong as well as slow. An index that remembers the last commit it counted answers one document in 0.03 to 0.06 seconds at every size measured, every document's count in half a second at 1,000,000 commits, and catches up a day of commits in under a second, because its catch-up cost depends only on the new commits. A history with merge commits gave the same times and the same counts.

What makes it safe is what it counts and what it refuses. Counting per Change, placed where the Change first reached the line, is what lets the same rule hold whatever merge method was used and whatever happened to the Change record afterwards. Refusing a shallow clone turns the worst failure measured, silent wrong counts, into an error naming the fix. Keeping it in the shared git directory gives every worktree one copy and keeps it out of every commit, so it can never be mistaken for a manifest, which was ruled out. The changed-path filters help everything else git does with history, cost minutes once per clone at 1,000,000 commits, and well under a second to keep current, so they are turned on everywhere rather than left to chance.

**When to revisit:** when a result cites a commit older than the range continuous integration fetches (a saved index restored in CI); when the first catch-up in a session takes more than a few seconds; when a Change record's declarations need to change after it merged in a way that should count.

## Options Considered

### A local index of Changes in the shared git directory (chosen)

A cache counting Changes per document along the first-parent line, caught up from its last commit.

**Advantages**

- 0.03 to 0.06 seconds for one document at every size measured; catch-up of a day in under a second.
- Correct where git alone is wrong: it tells altering Changes from corrections, and counts each Change once under any merge method.
- One copy for every worktree of a clone, never committed, rebuilt from history alone.

**Disadvantages**

- Every clone pays a first build: about 3 minutes at 1,000,000 commits.
- A copy without history (a shallow checkout, a release archive) gets no answer from it.
- Another piece of kernel code to keep correct, with its fault cases as tests.

### Git alone, with its changed-path filters

**Advantages**

- Nothing to build or keep.

**Disadvantages**

- 2 to 4 seconds per document at 1,000,000 commits, 81 seconds for every version of every document.
- Cannot tell an altering Change from a correction, so staleness is wrong as well as slow.
- A depth-1 clone answered one version for a document with 20,000.

### Counting Change records in the working tree

**Advantages**

- Works from the files alone, with no history.

**Disadvantages**

- 56 seconds at 1,000,000 commits, and the folder of Change records it reads is what grows worst.

### A committed manifest of versions

**Advantages**

- Readable without any tool.

**Disadvantages**

- A second home for history, edited by every request, which is what the versioning Decision ruled out.

## Consequences

- `task versions` (`engine-versions`) is a kernel tool every engine gets with its pin; `task versions -- prepare` is a step of session start.
- Change records are read by the index, so their home and shape matter to it: they live in dated folders (`decision:2026-11-26-the-kernel-document-kinds-and-their-fields`).
- Continuous integration does not build an index from nothing; until a saved index is needed, a pull request's check reads its own range.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
