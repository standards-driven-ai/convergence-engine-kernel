---
guideline_uuid: 92f9f085-c420-4398-acd4-f473bccdba67
guideline_slug: changes-and-commits
title: "Changes and Commits"
document_schema_version: 4
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, document_title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them"}
  - {document_kind: decision, document_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0, document_title: "Each commit names its one Change by trailer, chosen by a fixed rule"}
  - {document_kind: decision, document_uuid: 5f9f2d1b-4859-42c0-9da2-4dfdb027db2d, document_title: "A squash commit carries a trailer for each Change, and Changes store their paths only where squash merging is on"}
  - {document_kind: decision, document_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579, document_title: "A Change names the documents it covers, what asked for it and the engine that wrote it, and its sign-off is read from the tree that merged it"}
  - {document_kind: decision, document_uuid: c0157cdc-8a73-4a9c-bd8c-a1483271f63b, document_title: "A Change shows the sections it altered, and a Decision a pull request adds names each part it changes", backs_section: "The Checks"}
  - {document_kind: decision, document_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634, document_title: "An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is", backs_section: "Assumption Trailers"}
  - {document_kind: decision, document_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634, document_title: "An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is", backs_section: "Squash Merging"}
  - {document_kind: decision, document_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634, document_title: "An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is", backs_section: "The Checks"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", backs_section: "Merge Policy"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", backs_section: "Merges, Squashes and Rebases"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", backs_section: "Squash Merging"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", backs_section: "The Checks"}
  - {document_kind: decision, document_uuid: b396dec4-446a-45ae-b8fd-daab6641cf9a, document_title: "A document's version is each state that reaches the default branch, pull requests land only by merge commit, and only a pull request's head must pass lint", backs_section: "Commits That Fail Lint on Their Own Tree"}
  - {document_kind: decision, document_uuid: 424482e2-51fd-42a4-b7fe-30ed87952d77, document_title: "Commits are dated in UTC unless a group names its zone, and the commit hook refuses a date in another", backs_section: "Commit Dates"}
  - {document_kind: decision, document_uuid: d97ccb4a-54d5-48a6-b1ca-ee518ad666a1, document_title: "A migrating commit may reshape other open Changes' records as the migration writes them", backs_section: "Which Change a Commit Belongs To"}
  - {document_kind: decision, document_uuid: d97ccb4a-54d5-48a6-b1ca-ee518ad666a1, document_title: "A migrating commit may reshape other open Changes' records as the migration writes them", backs_section: "The Checks"}
  - {document_kind: decision, document_uuid: d97ccb4a-54d5-48a6-b1ca-ee518ad666a1, document_title: "A migrating commit may reshape other open Changes' records as the migration writes them", backs_section: "Commits That Fail Lint on Their Own Tree"}
  - {document_kind: decision, document_uuid: 511680cb-1795-4e54-8462-2367c7ec75d7, document_title: "Merge commits count toward no Change", backs_section: "Which Change a Commit Belongs To"}
  - {document_kind: decision, document_uuid: 511680cb-1795-4e54-8462-2367c7ec75d7, document_title: "Merge commits count toward no Change", backs_section: "Merges, Squashes and Rebases"}
  - {document_kind: decision, document_uuid: 511680cb-1795-4e54-8462-2367c7ec75d7, document_title: "Merge commits count toward no Change", backs_section: "Repairing Commits Made Without the Hook"}
  - {document_kind: decision, document_uuid: 511680cb-1795-4e54-8462-2367c7ec75d7, document_title: "Merge commits count toward no Change", backs_section: "The Checks"}
  - {document_kind: decision, document_uuid: dfea4f3f-0b11-4bcc-8f7d-ef790f119a5c, document_title: "A merge resolves conflicts mechanically, and a change of meaning is its own commit under a Change", backs_section: "Merges, Squashes and Rebases"}
---

# Changes and Commits

How each commit is tied to the Change it belongs to, how squashes and rebases keep that tie while a merge carries none, how commits made without it are repaired, and which checks read a range of commits. Read it before committing in a repository that requires Changes, before merging, and before changing the hook, the repair or the commit checks. What a Change record holds: `artifact-types/registry.md` § Change. Why: `decision:2026-12-15-each-commit-names-its-one-change-by-trailer`.

## What a Change Names

A Change names two different things in two fields, never one for both:

- **The standards it applied**, in `conforms_to`, each a reference object at the version it was read (`guideline:versioning` § Citations; the version is read by `versions.queries.cited_commit` alone, while its form is settled). A standard comes between a Decision and a Change: a Decision is listed there only where no standard will carry its rule, such as a Change that creates standards or kernel work no standard covers, and then with `no_standard_reason`, one line saying why (`CHANGE_CONFORMS_TO`).
- **The documents it creates or changes**, in `covers_documents`, each with its effect. A Decision made within the Change is listed there as `added`, which is how a Change cites the Decisions created in it.

Its text never lists those standards again: where how a standard was applied is not obvious from the change itself, the Rationale says so.

It also names what made it, in `written_by`: the agent definition at its version and the model, or the member, with the engine that recorded it. `engine-document new change` writes it from the harness, or from `--member-uuid` (`artifact-types/registry.md` § What Made a Document).

## Merge Policy

- **Every repository requires Changes**, workspaces included: `changes_required` is on unless a repository's `.engine-lint.yaml` turns it off. A repository meets the requirement when it moves its kernel pin to one with this support, so the pull request that moves the pin installs the hooks (`task install`) and records its first Change, which that pull request's commits name (`backlog:changes-required-in-every-repository`).
- Two keys in `.engine-lint.yaml` set the merge policy (`registry:configuration-keys`): `changes_required` (every commit names a Change; on by default) and `squash_merge_allowed` (off by default). Who must sign a Change is `change_signer` in `.engine-review.yaml` (`registry:configuration-keys`).
- **Pull requests land by merge commit.** Squash only where `squash_merge_allowed: true`, which is set to match the host's merge settings when the steward is initialized, and by hand until that step is built (`backlog:changes-required-in-every-repository`).
- **A rebase merge, a fast-forward and a direct push to the default branch are unsupported and refused** (`CHANGE_LANDED_BY_MERGE`). Each puts every commit of a pull request on the first-parent line, where each would be a version of every document it changes (`guideline:versioning` § A Document's Number) and a commit that fails lint on its own tree would sit (§ Commits That Fail Lint on Their Own Tree). There is no setting for linear history yet (`backlog:a-setting-for-linear-history-on-the-default-branch`).
- No setting here is read from an environment variable.

## Which Change a Commit Belongs To

Every commit other than a merge carries exactly one `Change-UUID:` trailer, added by the `commit-msg` hook (`.githooks/commit-msg`, which runs `engine-document add-change-trailer`; `task install` and the scaffold set `core.hooksPath`). The hook decides, in this order, and stops at the first step that settles it:

1. **The message names it.** `git commit --trailer "Change-UUID: <uuid>"` (git-commit Documentation, Git project, https://git-scm.com/docs/git-commit, `--trailer`, read 2026-12-16). It must be an open Change: its record is in the tree being committed and not on the default branch. A message naming two Changes, or one Change while a staged path is claimed only by others, is refused.
2. **The paths claim it.** An open Change claims its own record, each document its `covers_documents` declares, and each path its `changed_paths` lists. When every claimed staged path is claimed by one Change, that Change; paths nobody claims go with it. While another Change is selected (step 4), the commit is refused instead, naming the claiming Change, the trailer and the `engine-document select-change` command that would commit it there. Paths claimed by different Changes are refused: split this commit. Paths claimed alike by several take the selected Change if it is among them, else the commit is refused.
3. **A backlog-only commit names none.** Where every path it changes is a backlog item at its home (`backlog/{slug}.md`) or a run log (`guard-log/`) and no open Change claims one, it is made without a trailer, even with a Change selected (§ Backlog-Only Changes).
4. **The worktree's selection.** `engine-document select-change <uuid-or-slug>` (`--clear` to clear) keeps one Change per worktree, in the worktree's own git directory, never committed. `engine-document new change` selects the Change it creates unless given `--no-select`. A selected Change that is no longer open is refused. When step 2 named one Change while another is selected, the commit is refused, with or without unclaimed paths beside the claimed ones, so a file is never credited to a Change nobody chose.
5. **Nothing settles it.** The commit is refused, naming the three commands above; only where `changes_required: false` is it made without a trailer.

A worktree may hold many open Changes; a Change may have many commits; a commit has one Change.

One exception keeps a shape change whole: a commit whose Change declares a document `migrated` in `covers_documents` may also change other open Changes' own records, each only as the migration chain writes it from its text in the commit's parent, with citations of documents and headings the same commit renames rewritten to their new names. A document is renamed where a path the commit removes and one it adds hold the same UUID; a heading, where a document the commit changes holds another heading in its place. The hook leaves those records out when it chooses the commit's Change; a record changed in any other way, or under a Change that migrates nothing, is still another Change's, and a document another Change covers is never taken this way (`decision:2026-12-31-a-migrating-commit-may-reshape-other-open-changes-records-as-the-migration-writes-them`).

## Backlog-Only Changes

A backlog item records work found, not a change to what the repository does, so editing only backlog items needs no Change and makes no version of them (`guideline:versioning` § A Document's Number). Why: `decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers`.

1. **A commit is backlog-only** when every path it changes is a backlog item at its home or a run log. It is accepted with no `Change-UUID` trailer (`CHANGE_COMMIT_TRAILED`), and a commit with no Change touching a backlog item is no disagreement (`engine-versions agreement`, `check-changes`). One that names a Change is accepted too, and its Change must declare what it touches, as any Change does (`CHANGE_DOCUMENTS_IN_COMMITS`).
2. **A range is backlog-only**, a pull request's included, when every path it changes, run logs aside, is a backlog item at its home or the record of a Change that covers only backlog items the range changes, and at least one backlog item changed. The backlog's `README.md` is not a backlog item. So a pull request whose Changes, one or several, all cover only backlog items is backlog-only, as is one with no Change at all; a Change covering any other path makes the whole range not backlog-only. The answer is read over the whole range from its merge base, never a part of it, by one predicate every tool calls (`convergence_engine_kernel.backlog_only.range_is_backlog_only`).

## Merges, Squashes and Rebases

- **A merge counts toward no Change.** No merge carries a `Change-UUID` trailer, whether git merged it cleanly or it resolved conflicts: the `commit-msg` hook adds none, even with a Change selected, and refuses a merge whose message names one. A trailer on a merge already made, such as a pushed merge made under the earlier rule, names nothing: no check reports it and no tool credits it. Why: `decision:2027-01-01-merge-commits-count-toward-no-change`.
- **A merge's own edits belong to no Change.** The text a merge writes while resolving a conflict is credited to no Change on either side, and a version it makes lists no Change for it (`guideline:versioning` § A Document's Number). Resolve a conflict mechanically only, keeping the text each side wrote in the order and form the file requires; an edit that changes meaning is part of a Change, made in a commit of its own under the Change that covers the document (`decision:2027-01-02-a-merge-resolves-conflicts-mechanically-and-a-change-of-meaning-is-its-own-commit`).
- **A rebase** of a branch replays each commit as `git cherry-pick` would (git-rebase Documentation, Git project, https://git-scm.com/docs/git-rebase, § Description, read 2026-12-16), message and trailer with it. A branch may be rebased before it merges; it still lands by merge commit.
- **A squash** (`git merge --squash`, which stages the merged result for one ordinary commit: git-merge Documentation, Git project, https://git-scm.com/docs/git-merge, `--squash`, read 2026-12-16; and a host's squash merge) carries one trailer for each Change whose record it adds; with none, it belongs to those Changes. Several are refused where squash merging is off, by the hook and on the default branch (`CHANGE_SQUASH_ALLOWED`).

## Squash Merging

A squash merge of several commits keeps neither the commits' trailers nor which paths each Change changed: its message is the host's, by default the pull request's title and a list of its commits (Configuring commit squashing for pull requests, GitHub, https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/configuring-commit-squashing-for-pull-requests, read 2026-12-16), and git reads trailers only from the block that ends a message (git-interpret-trailers Documentation, Git project, https://git-scm.com/docs/git-interpret-trailers, § Description: "The trailer block is by definition at the end of the commit message", read 2026-12-16). Why paths are stored: `decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on`. Where `squash_merge_allowed: true`:

- Each Change stores `changed_paths` and `branch_commits` before it merges: every path the commits naming it change, its own record included, and those commits, oldest first. `engine-document write-changed-paths --base <branch>` writes both for every open Change named in the range; commit each record on its own, since two Change records in one commit are two Changes. The commit that records the list leaves itself out, as may any later commit that changes only the Change record.
- After a squash merge, the commits in `branch_commits` stay reachable only through the host's pull-request ref (on GitHub, `pull/<number>/head`: Checking out pull requests locally, GitHub, https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/checking-out-pull-requests-locally, read 2026-12-16), not the default branch: a clone of the default branch alone cannot read them.
- In the pull request, each Change's `changed_paths` equals what its commits change, and its `branch_commits` are its commits (`CHANGE_PATHS_POLICY` when missing, `CHANGE_PATHS_MATCH_SQUASH` when different).
- On the default branch, a squash commit's changed paths are the union of its Changes' `changed_paths`; a path listed that exists on neither side (added and removed again) is allowed (`CHANGE_PATHS_MATCH_SQUASH`).

- Beside them, each Change stores `changed_sections`, written by the same command: for each Markdown file its commits change, other than a Change record, the sections they altered, named as the context tool names them. It keeps which Change made which part of a version once the squash has dropped the commits: `task versions -- parts UUID` reads it (`guideline:versioning` § A Document's Number). In the pull request it equals what the commits altered (`CHANGE_PATHS_POLICY` when missing, `CHANGE_PATHS_MATCH_SQUASH` when different).
- Beside them, each Change stores `assumption_paths`, written by the same command: for each Assumption its commits name in a `Relies-On-Assumption-UUID` trailer, the paths those commits change, Change and Assumption records left out, since the squash keeps none of those trailers either (§ Assumption Trailers). In the pull request they equal what those commits change (`CHANGE_PATHS_POLICY` when missing, `CHANGE_PATHS_MATCH_SQUASH` when different).

Where it is off, no Change stores `changed_paths`, `branch_commits`, `changed_sections` or `assumption_paths` (`CHANGE_PATHS_POLICY`): git gives them from the commits that name it.

## Repairing Commits Made Without the Hook

`engine-document add-missing-change-trailers` trailers every commit missing its trailer that no remote-tracking branch holds, by the same rule: `--assign COMMIT=CHANGE` is the explicit choice for one commit, the Changes open at HEAD claim paths, and the worktree's selection decides the rest. A merge stays without one. It makes the commits again over the same trees, authors, committers and times, so the working tree and index never change, and moves the branch once, only when every commit could be assigned; `--dry-run` shows the plan. **A pushed commit is never rewritten**: it is reported, and it stays without its trailer. Run it before the first push. It refuses while a merge, rebase, cherry-pick or revert is in progress. A signed commit is signed again with the key git is configured to sign with (`user.signingkey`, and `gpg.format` for an SSH or X.509 key); where git cannot sign, the repair is refused, naming that fix, and nothing is rewritten, so a signature is never dropped. An unsigned commit stays unsigned.

## Assumption Trailers

A commit names each Assumption its files rest on in a `Relies-On-Assumption-UUID: <assumption_uuid>` trailer, one for each, beside its one `Change-UUID` (`git commit --trailer 'Relies-On-Assumption-UUID: …'`). Why: `decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap`.

- **Read from the trailer block alone**, as git reads trailers (git-interpret-trailers Documentation, Git project, https://git-scm.com/docs/git-interpret-trailers, § Description, read 2026-12-16); the key quoted anywhere else in a message names nothing.
- **A commit naming an Assumption holds only files resting on every Assumption it names.** Commit the Change and Assumption records on their own, since they never rest on one. The `commit-msg` hook refuses a trailer naming no Assumption record in the tree being committed, and one on a commit holding a Change or Assumption record; whether each other file rests on the Assumption is the committer's to judge.
- **A merge or a squash takes none.** Its files were committed under their Assumptions already, or, where squash merging is on, are stored in the relying Change's `assumption_paths` (§ Squash Merging); the hook refuses one.
- **The Change whose commit names an Assumption relies on it**, listing it in `relies_on_assumptions`.
- **Before a push**, `engine-document add-assumption-trailers COMMIT=ASSUMPTION_UUID… [--dry-run]` adds trailers to unpushed commits, making each again over the same tree as `add-missing-change-trailers` does and signing a signed one again; a pushed commit is never rewritten.
- **After a push, correct a trailer on a later commit**, which may change nothing else (`git commit --allow-empty`): `Repairs-Assumption-Path: {assumption_uuid} {path}` for a file that rests on the Assumption and no commit named, which is committed under it from that commit; `Releases-Assumption-Path: {assumption_uuid} {path}` for a file named that does not rest on it, which leaves the answer until a later commit names it again. One trailer per file; several commits may carry trailers for one Change or one Assumption. The hook refuses a correction on a merge or a squash, naming no Assumption record in the tree, or repairing a file not in the tree or a Change or Assumption record. Where squash merging is on, `write-changed-paths` folds the corrections a Change's own commits make into its `assumption_paths`.
- **What it gives.** The files committed under an Assumption, not every file that rests on it: every path a commit naming it changed, and, where squash merging is on, the paths a relying Change stores for it, each from its first such commit and shown present, moved or gone (`guideline:finding-context`).

## Commit Dates

Why: `decision:2026-12-31-commits-are-dated-in-utc-unless-a-group-names-its-zone`.

1. **Commits are dated in UTC**, or in the zone a group names in `other.commit_timezone` (`registry:configuration-keys` § group-configuration.yaml) for its own workspaces; an official repository's are always in UTC. Both the author date and the committer date carry the zone's offset at their moment.
2. **Agents commit in it without being told**: `engine-harness install` sets `TZ` in Claude Code's project settings. Where a harness has no such setting, and in a person's own terminal, set it on the command: `TZ=UTC git commit …`.
3. **The pre-commit hook refuses any other offset** (`engine-lint commit-timezone`), naming the fix and giving the friction-disclosure notice (`guideline:configuration` § Defaults That Add Friction). An amended commit keeps its author date, so it takes `--reset-author`.
4. **A clean merge runs no pre-commit hook, and git's documentation names none for a rebase or a cherry-pick**: git runs it for `git commit`, the commit that concludes a merge with conflicts included, a clean merge runs `pre-merge-commit`, which the kernel does not install (githooks, Git project, https://git-scm.com/docs/githooks, § pre-commit and § pre-merge-commit, git 2.98.0, read 2027-01-01). So it is made with `TZ` set, and a rebase of commits dated in another zone adds `--reset-author-date`.

## The Checks

`engine-lint commits --base <ref> [--head <ref>] [--default-branch]` reads the commits `head` reaches and `base` does not: before a push, by the `pre-push` hook (`--pre-push`, which reads the pushed refs git gives it: a branch from the default branch, as CI reads its pull request, and a push to the default branch from what the remote holds; a Change is signed after its branch is pushed, so `CHANGE_REVIEWED` stops only a push to the default branch), in CI on a pull request (`--base` its base), on each push to the default branch (`--base` the tip before the push, with `--default-branch`), and for the steward.

| Check | Fails when |
| --- | --- |
| `CHANGE_RANGE_UNRESOLVED` | The range cannot be read whole: a revision not here, a shallow boundary inside it, git failing. Nothing else is judged, and the check is always blocking |
| `CHANGE_COMMIT_TRAILED` | A commit other than a merge names no Change where Changes are required and it is not backlog-only (§ Backlog-Only Changes), or several outside a squash; a commit changes another open Change's own record beyond what the migration chain and the commit's renames write, or under a Change that declares nothing `migrated` (§ Which Change a Commit Belongs To). A merge is not judged: a trailer on one names nothing (§ Merges, Squashes and Rebases) |
| `CHANGE_TRAILER_RESOLVES` | A trailer on a commit other than a merge is not a version 7 UUID, names no Change record at `head`, or names a Change already merged |
| `CHANGE_HAS_COMMITS` | A Change opened in the range has no commit that changes anything but Change records; a merge is never one of its commits |
| `CHANGE_DOCUMENTS_IN_COMMITS` | A Change declares a document its commits did not touch, its commits touch a document it does not declare, its record is outside its day's folder, or, on the default branch, a merged Change record was edited (`guideline:versioning` § The Index) |
| `CHANGE_PATHS_POLICY` | Where squash is allowed, a Change opened in the range stores no `changed_paths`, no `changed_sections` where its commits alter Markdown sections, or no `assumption_paths` where its commits name an Assumption; where it is not, any Change stores them (document lint) |
| `CHANGE_PATHS_MATCH_SQUASH` | Where squash is allowed, stored paths differ from the commits', `changed_sections` from the sections they altered, `assumption_paths` from what the commits naming each Assumption change, or a squash commit's paths from its Changes' |
| `ASSUMPTION_TRAILER_RESOLVES` | A `Relies-On-Assumption-UUID` trailer names no Assumption record at `head` |
| `ASSUMPTION_TRAILER_RELIED_ON` | A commit names an Assumption its Change does not list in `relies_on_assumptions` |
| `ASSUMPTION_TRAILER_REPAIR` | A repair or release trailer names no Assumption record at the range's tip, or a release names a file no earlier commit holds under that Assumption |
| `ASSUMPTION_LIVE_KEPT` | The range deletes an Assumption that is live at its base |
| `ASSUMPTION_OVERTURN_ASKED` | The range replaces or alters a live Assumption without its owner's agreement in `overturned`, and no danger setting, "don't ask me about this one again" or told settled overturn allows it (`guideline:assumptions-objections-and-waivers` § Assumptions, 7) |
| `ASSUMPTION_FILL` | An Assumption the range adds is recorded without asking under `advanced.assumptions.gap_filling: ask`, or names a loss |
| `ASSUMPTION_STANDARDS_GAP` | An Assumption the range adds fills a gap in the standards for an owner who has `advanced.assumptions.gaps_proposed_as_standard_changes` on |
| `CHANGE_SQUASH_ALLOWED` | With `--default-branch`, a commit landed carrying several Changes where squash merging is off |
| `CHANGE_LANDED_BY_MERGE` | With `--default-branch`, a commit landed on the first-parent line that is neither a merge commit, nor the root, nor, where squash merging is on, a squash: one adding the record of a Change opened in the range. A rebase merge, a fast-forward and a direct push are refused (§ Merge Policy) |
| `CHANGE_REVIEWED` | A Change opened in the range carries neither a member's mark nor, where none of its paths requires one, a guardrail's pass shown by a run log the range adds. `change_signer` is read from the tree that merges the Change |
| `CHANGED_PART_BACKED` | Where a standard's header names a Decision the range adds, a part of it the range adds, changes, moves or retitles is named in `backs_section` on no such Decision's entry, by its heading or one above it; a removed part is answered for by the part above it, and a removed top-level part or a changed opening by a new Decision backing the standard whole. A standard the range adds is backed whole or part by part; the header is no part. A top-level part only correcting commits changed, each under Changes recording the standard `corrected`, needs no Decision; a merge is never a correcting commit. Read from where the base meets the head (`decision:2026-12-28-a-change-shows-the-sections-it-altered-and-a-new-decision-names-them`) |

Document lint (`engine-lint .`) keeps checking each Change on its own: `CHANGE_COVERS`, `CHANGE_REQUEST_LINK`, `CHANGE_SIGN_OFF` and `CHANGE_UNSIGNED`, with a Change's paths read from its commits where it stores none.

## Commits That Fail Lint on Their Own Tree

Only a pull request's final commit must pass lint. The `pre-commit` hook lints the working directory, which holds more than the commit being made, so a commit can pass the hook while its own tree fails. On a kernel branch of 296 commits, 72 failed lint on their own tree, from three causes:

1. **A shape change committed one record a commit.** Each other open Change record stayed in the old shape until its own commit named its Change (56 of the 72). A migrating commit now reshapes those records itself (§ Which Change a Commit Belongs To), so this cause is gone.
2. **A citation of a document a later commit, under another Change, adds** (9).
3. **A kind changed apart from its template or vocabulary** (7).

The root is that a commit names one Change while the working directory holds the work of several. Where two Changes each cite what the other adds, no order of their commits passes at every step. A fault is searched along the default branch's first-parent line, where every tree is a merged head that passed.
