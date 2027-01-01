---
decision_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d
decision_slug: 2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages
title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-03
concerns: [change-control, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: c4d9d6eb-850a-4ff7-9365-a50bafc2af6d, document_title: "Semantic versioning for the kernel"}
cites_decisions:
  - {document_kind: decision, document_uuid: d5f39400-7bfb-4a44-839b-d92a7a35fa8d, document_title: "Engines pin the kernel by commit until it is open-sourced, then by semantic version"}
  - {document_kind: decision, document_uuid: f0316a5d-1714-4799-96db-491c2562ff5b, document_title: "The kernel keeps a local version index, and every clone turns on git's changed-path filters"}
---

# Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release

## Challenge Statement

Standards, designs and other files change under many parallel requests, each in its own worktree, at a planned rate of about 1,000 merged requests a day. Parallel worktrees that each raise a stored version number can merge to the same number without a merge conflict although the versions differ, and a citation of "the current or next version" of a file is wrong when another request merges first. A result must still say what it was built on, so that it can be found out of date when what it cites changes intent. Several versions of a file may be live at once, as in an A/B test, and an old major version may need security patches long after the next one ships. Workspaces may allow squash merging, which leaves a request's branch commits unreachable, while the kernel's and engines' repositories do not. Whatever is chosen must answer at scale: a whole design 6 or 12 months back, every version of a file, and whether a citation is out of date, each in a fraction of a second.

Measured on synthetic repositories of up to 1,000,000 commits: reading a file at a known commit does not grow with history (0.05 to 0.16 seconds); listing one file's versions with git alone took 2 to 4 seconds even with git's changed-path filters, and 0.03 to 0.06 seconds from a local index (`decision:2026-12-08-the-kernel-keeps-a-local-version-index`). Six commits made within one second shared one timestamp, and a commit dated 2020 merged in 2026. A YAML file holding two arms of a variant parsed without error and the reader took the last arm. Of eighty cherry-picks onto a release tag, all 43 conflicts were where the line next to the fault had changed since the release. With union merging, 50 branches each adding a row merged with no conflict and every row once; two edits of one row kept the key twice and a deleted row came back, both without a conflict.

## Decision

- **Git holds history.** No version number is written into a file, no manifest of versions is generated, and no copies or archive of old versions are kept. A tool works out a version when one is needed, or stamps it at release time.
- **A commit names a state, a UUID names a thing, and nothing else is written.** States are cited by full commit hash; things by their kind's UUID (version 4 standing, version 7 time-ordered). Integers and dates are worked out for display only.
- **A document's number** is 1 plus the Changes that altered it, counted per Change up to a commit on the default branch's first-parent line. A change that would lead an implementing agent to build something different alters; one that would not corrects; unclear alters. One altering Change per document per pull request: two Changes in one pull request fold into one. An early merge and a revert count again.
- **A citation is the document plus the commit it was read at**, a merged commit on the first-parent line of the default branch of the repository that holds the document, never a branch commit; one read-at commit per result, with an exception on any single citation. A document changed in the same request is cited by that Change's UUID. A citation never says "current" or "next". It is out of date when an altering Change reached the line after its read point; a correction never makes it so.
- **Squash merging, where a workspace allows it,** orphans nothing: a read-at commit is already merged, and a Change resolves to wherever it reached the line, the squash commit included, so nothing is rewritten at merge.
- **Semver only for interfaces and packages**: anything someone building on or integrating with must change for on a major, or may delay on a minor. Engines and standards use it. A workspace has no version; its state is its commit. How a site or system someone builds is versioned is set by the standards they select.
- **Every 0.x.x is a pre-release**, with no alpha or beta label. A 0.x line may receive patch releases; the major becomes 1 only at the official release.
- **Several live versions** are variants: marked arms under one variant UUID inside a prose document, and a second file for a file a program parses. The form is settled now; the renderer is built at the first real test.
- **An old line kept for patches** is a maintenance branch of the same repository, made from the release tag when its first patch is needed. Fixes land on the default branch and are picked back, each backport its own Change naming the one it backports; a maintenance branch is never merged upward. A separate project only when different people own the old line.
- **Shared numbers and lists** that cause merge conflicts are removed where no required function is lost. Registry tables stay; a table that only gains rows is merged by git's union driver and checked after the merge for keys listed twice and rows out of order, with a command that re-sorts.
- **Scale.** Cost is accepted while it grows linearly; Change records live in dated folders, every clone keeps git's changed-path filters and a local index, tags are kept for releases, and a repository nearing one merged pull request a minute or 10 GB is split.

How each rule is applied: `guideline:versioning`.

## Rationale

The overall perspective is that history has one home, git, and that anything written beside it is a second home that drifts under parallel work. A stored number is the clearest case: two worktrees each raise it to the same value and nothing conflicts at merge. So the version is worked out after merging, when it is actually known, and what a file holds can never disagree with history. The same reasoning decides what names things. A commit hash exists without anyone writing it, names an exact state, and orders two states by ancestry; nobody raises it, so two requests cannot disagree about it. A timestamp names no exact state and orders nothing reliably, since commits share seconds and carry any date their author gives. A UUID names a thing, not a state. An integer names a state only beside a commit, so it is shown, never stored.

Citations follow. A citation that named a number when work began would put a number back into a file and read as "this work makes the next one". Naming the commit the document was read at needs no number and cannot be made wrong by another request merging first. The read-at commit has to be one already merged, on the first-parent line, because that line is the one thing every merge method preserves: a squash or a rebase leaves a request's own commits unreachable, but never removes a commit already on the default branch. A document the same request changes has no merged commit yet, so it is cited by the Change that changes it; once the request merges, by any method, that Change has exactly one place on the line, the squash commit included, and the citation resolves there without a merging tool rewriting anything. Staleness is judged by altering Changes only, because a correction does not change what an implementer would build; git alone cannot tell the two apart, which is one reason the index exists.

Semver carries meaning where someone else depends on what is versioned, so it is kept for interfaces and packages. A workspace has no integrator, so its commit is its version, and how a site someone builds is versioned belongs to the standards they choose. Calling every 0.x.x a pre-release says what alpha and beta labels would without a second scheme; allowing a 0.x line patch releases means a workspace pinned at 0.3.0 can take a security fix without taking whatever 0.4.0 breaks, while the major stays 0 until the official release says the interface is stable.

Variants answer a need history cannot: several versions live at once. Inside a prose document, marked arms keep everything shared in one place, so an edit to shared text is made once and cannot drift; in a parsed file, two arms in one file are read silently wrong, so the variant is a second file. Old release lines follow the practice of the projects that do this at scale: a branch of the same repository keeps the trace to the original fix resolvable, landing fixes on the default branch first keeps that branch complete, and never merging upward keeps release commits out of it. Union merging fits tables that only gain rows and is silently wrong for edits and deletions, so it is paired with a check after the merge rather than trusted alone.

**When to revisit:** if looking up a past version, a document's versions or a citation's staleness takes more than a fraction of a second at the expected rate; if cost grows faster than linearly; if the host applies union merging itself, or a table under union conflicts repeatedly; when the first real A/B test starts, or the first 1.0.0 release has a successor.

## Options Considered

### Git as the only history, versions worked out by a tool (chosen)

No version numbers or manifests in files; a tool works out versions from git; semver only for interfaces and packages; live alternatives stored as variants.

**Advantages**

- One home for history, so nothing in a file can disagree with it.
- No colliding numbers from parallel worktrees, because the version is worked out after merging.
- Nothing to copy or archive, and fewer merge conflicts, since no shared number is edited by every request.
- Semver is kept where it tells an integrator something.

**Disadvantages**

- Every lookup needs history and a tool; a shallow checkout, a release archive or an installed standard module shows no number unless one is stamped when the copy is made.
- At the planned rate git alone is too slow for a file's versions, so a local index is needed.

### Version numbers and per-version files in the repository

Each file and system carries a version number; each version is its own file; versions out of use move to an archive.

**Advantages**

- An old version is read directly, without git.
- The archive keeps versions out of use out of the working directory.

**Disadvantages**

- Parallel bumps collide silently.
- Each file tracks the versions it applies at, a second home for what git records; the copies and archive drift.

### A citation by the document's number when work began

The first pass's form: the document, its number when work began, and any Change in the same request.

**Advantages**

- A reader sees at a glance which version was used, from the files alone.

**Disadvantages**

- A number is written into a file again, and reads as "this work makes the next one".
- The number has to be counted from Change records in the working tree, 56 seconds at 1,000,000 commits.

### A citation by the document and its read-at commit (chosen)

The document's UUID and the merged commit it was read at; one per result; a Change UUID for a document changed in the same request.

**Advantages**

- Nothing in a file is raised or counted, so no order of merges makes it wrong.
- Thirty citations share one hash.
- Holds under squash, rebase and merge commits, since a merged commit stays on the first-parent line.

**Disadvantages**

- A number and staleness need the index.
- A session must cite a merged commit, not the branch commit it happens to be on; the tool prints the right one.

### A branch commit as the read point, rewritten at merge

A citation names whatever commit the session read at, and the merging tool rewrites branch commits once the request merges.

**Advantages**

- The session writes the commit it is on.

**Disadvantages**

- Under squash or rebase the branch commit becomes unreachable, so every citation depends on the merging tool running, and a merge made without it orphans them.
- A merge rewrites files the request's reviewers approved.

### Semver for everything

**Advantages**

- One scheme everywhere; major, minor and patch can still signal a shift, an extension or an iteration internally.

**Disadvantages**

- Internal systems and workspaces pay its cost with no integrator to serve, and a stored version brings back the collisions.

### Only the newest 0.x line is supported

**Advantages**

- One line to patch before 1.0.0.

**Disadvantages**

- A workspace pinned at 0.3.0 gets a security fix only by taking 0.4.0 and whatever it breaks.

### Duplicate files or a long-lived branch for variants

**Advantages**

- Each version is whole and separate.

**Disadvantages**

- Duplicate files drifted on every shared line in a test of ten requests, and keeping the variant silently lost those edits; editing both copies doubled the work.
- A branch needed hand resolutions on six of ten requests, and one search by the variant cannot find its parts.

### Marked arms in prose, a second file for parsed files (chosen)

**Advantages**

- Shared text exists once; a search by the variant UUID finds every part; concurrent edits near the varied text conflicted rather than merging wrongly (nine of eleven pairs, none wrong).

**Disadvantages**

- Every reader has to render the arms first, a real cost to lint, search and the context tool.
- Blocks can cross after a clean merge, so a check on the merged result is needed.

### An old line as a separate project

**Advantages**

- The old line's owners work apart from the default branch.

**Disadvantages**

- The trace to the original fix stopped resolving once fetched objects were pruned.
- Worth it only when different people own the old line.

### Union merging alone, or rows inserted at their sorted place

**Advantages**

- Union alone needs no check; sorted inserts need no merge driver.

**Disadvantages**

- Union alone silently keeps both edits of a row and brings deleted rows back.
- Sorted inserts conflicted on 32 of 50 single-row additions at 20 rows, and every addition to a table ordered by date lands at the end.

## Consequences

- `guideline:versioning` holds every rule above; `task versions` works out numbers, lists versions, finds out-of-date citations, prints the commit to read at and checks that Changes and commits agree.
- `engine-lint` refuses a read-at commit that is not merged (`READ_AT_COMMIT`) and a union table out of order or with a key twice (`TABLE_ORDER`); `engine-document sort-tables` re-sorts.
- The kernel's semver plan (`backlog:kernel-versioning`) applies to the kernel as a package.
- Variants' renderer and checks, and the maintenance-branch procedure for repositories of many standard modules, wait for their first use.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
