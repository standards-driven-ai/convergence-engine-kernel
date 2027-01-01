---
decision_uuid: 5f9f2d1b-4859-42c0-9da2-4dfdb027db2d
decision_slug: 2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on
title: "A squash commit carries a trailer for each Change, and Changes store their paths only where squash merging is on"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-15
concerns: [change-control]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
  - {document_kind: decision, document_uuid: f45700cb-86da-4e86-9b20-7ada6937c433, document_title: "A Change records one change to one thing, split by what it concerns"}
revises:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields", part: "a Change's changed_paths"}
---

# A squash commit carries a trailer for each Change, and Changes store their paths only where squash merging is on

## Challenge Statement

A squash merge replaces a pull request's commits with one. `git merge --squash` stages the merged result for an ordinary commit with a message of its own (git-merge Documentation, Git project, https://git-scm.com/docs/git-merge, `--squash`, read 2026-12-16), and the host's squash commit message is its own: GitHub's, for one, is by default the commit's own title and message when the pull request holds one commit, and the pull request's title and a list of its commits when it holds two or more, or a form the repository chooses (Configuring commit squashing for pull requests, GitHub, https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/configuring-commit-squashing-for-pull-requests, read 2026-12-16). So once a squash folds more than one commit, the trailers that tied each commit to its Change are not kept as trailers, since git reads trailers only from the block that ends a message (git-interpret-trailers Documentation, Git project, https://git-scm.com/docs/git-interpret-trailers, § Description: "The trailer block is by definition at the end of the commit message", read 2026-12-16), and git can no longer say which paths each Change changed. The ruling sets squash merging off by default, set when the steward is initialized and configurable per repository; that a squash commit carries one trailer per Change; that `changed_paths` is stored on a Change only where squash merging is on; and that the default-branch push check fails on a squash commit carrying several trailers where squash is not allowed. Until now every Change stored `changed_paths`, a second home for what git already holds.

## Decision

- **`squash_merge_allowed`** in `.engine-lint.yaml`, `false` by default, says whether this repository's pull requests may land as one squash commit. It is set to match the host's merge settings when the steward is initialized, and each repository may change it.
- **Where it is off,** no Change stores `changed_paths` or `branch_commits` (`CHANGE_PATHS_POLICY`); its paths and commits are read from the commits that name it. A commit that lands on the default branch carrying several Changes fails (`CHANGE_SQUASH_ALLOWED`, `engine-lint commits --default-branch`), and the hook refuses such a squash locally.
- **Where it is on,** each Change stores `changed_paths` before it merges: every path its commits change, its own record included (`engine-document write-changed-paths --base …`; `CHANGE_PATHS_POLICY`, `CHANGE_PATHS_MATCH_SQUASH` in the pull request's range). A squash commit carries one trailer per Change, or, with none, belongs to the Changes whose records it adds; its changed paths are the union of those Changes' `changed_paths`, a path listed that exists on neither side, added and removed again, excepted (`CHANGE_PATHS_MATCH_SQUASH`).
- **Where it is on, each Change also stores its commits**, as `branch_commits`, written by the same tool, so the branch's commits are not lost to the Change when a squash folds them. The commit that writes the list leaves itself out, since a commit cannot name itself. After a squash merge those commits stay reachable only through the host's pull-request ref, never the default branch, so they are a record of the branch's history, not a path to it from the default branch.
- The rules are `guideline:changes-and-commits` § Squash Merging and `artifact-types/registry.md` § Change.

## Rationale

A squash of several commits keeps their trailers at most as text inside one message, not in the block that ends it, where a rebase replays each commit with its message (git-rebase Documentation, Git project, https://git-scm.com/docs/git-rebase, § Description, read 2026-12-16), so storing paths is needed only where it is allowed, and storing them elsewhere would give a fact two homes that drift. Checking the stored paths against the commits before the merge, and the squash commit against the stored paths after it, keeps the stored copy exact while it is the only one.

**When to revisit:** when a host's squash keeps per-commit trailers; when paths need their effect (added, changed, removed, renamed) recorded beside them.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `changed_paths` becomes optional on the change kind; `engine-document new change` takes `--changed-path` only where squash merging is on.
- A repository turning squash merging on writes the paths of its open Changes with `write-changed-paths`; Changes already merged keep none.
- Sign-off reads a Change's paths from its commits where it stores none (`CHANGE_SIGN_OFF`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
