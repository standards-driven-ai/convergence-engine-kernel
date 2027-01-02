---
decision_uuid: da097983-fd37-4d60-9be3-18ca5ee9012d
decision_slug: 2026-12-15-an-agent-that-merges-a-pull-request-deletes-its-branch-in-the-same-step
title: "An agent that merges a pull request deletes its branch in the same step, in every engine"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [change-control, session-conduct]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
related_records:
  - {record_kind: guideline, record_uuid: caa73328-4f82-42eb-a609-68ee87951f18, record_title: "Repository Routing"}
---

# An agent that merges a pull request deletes its branch in the same step, in every engine

## Challenge Statement

When an agent merges a pull request and deletes its branch later, the deletion can be forgotten or cut short. Merged branches then pile up on the remote, where they are mistaken for live work and invite commits that will never merge. This holds for every session that merges, whether it works through the steward or directly with an engine, so the rule belongs in the kernel, which every engine runs on, and not in one engine or in a standard an engine may leave unselected.

## Decision

1. **An agent that merges a pull request deletes its branch in the same step**, in every repository that runs on the kernel: `gh pr merge N --merge --delete-branch`, with `--squash` or `--rebase` in place of `--merge` where the repository uses that method.
2. **Where a worktree holds the branch**, git does not delete the local branch, so the agent deletes the remote branch with `git push origin --delete <branch>` if the merge left it. The local branch goes when the worktree is removed.
3. **Where open pull requests are based on the merging pull request's branch**, the agent first moves each of them to the merging pull request's base (`gh pr edit M --base <base>`), and merges only once every move has succeeded. A move that fails stops the merge.
4. **This rule says how an agent merges, not when it may.** When it may: `decision:2026-12-15-never-merge-covers-the-default-branch-only`.

The rule: `guideline:repository-routing` § When and Where to Push. The scaffold's `CLAUDE.md` carries it to new engines.

## Rationale

Deleting the branch as part of the merge leaves no state in which the branch is merged but still present. `gh pr merge` deletes the local and remote branch after the merge when given `--delete-branch`, and takes `--merge`, `--rebase` or `--squash` for the method; `gh pr edit` changes a pull request's base with `--base` (`gh pr merge --help` and `gh pr edit --help`, gh 2.93.0).

Point 2: git refuses to delete a branch a worktree has checked out. Tested on 2027-01-01 with git 2.39.5: in a repository with branch `feature` checked out in a second worktree, `git branch -D feature` exited 1 with "Cannot delete branch 'feature' checked out at …". git's own documentation does not say so: the git-branch and git-worktree manual pages (the Git project, git 2.39.5, read 2027-01-01) say only that `git worktree add` refuses a branch checked out elsewhere, so the test is the evidence. So the local half of `--delete-branch` cannot succeed there, and the agent makes sure the remote half is done.

Point 3: `--delete-branch` closes a pull request based on the deleted branch rather than moving it. Tested on 2026-12-29 with gh 2.93.0 in a private scratch repository made for the test: pull request A from branch `a` into `main`, and pull request B from branch `b` into `a`. With GitHub's automatic head-branch deletion off, and again with it on, `gh pr merge A --merge --delete-branch` deleted `a` and left B closed with base `a`. With it on and `gh pr merge A --merge`, GitHub deleted `a` itself and B stayed open, moved to `main`. GitHub's documentation says that when a head branch is deleted after its pull request merges, GitHub changes the base of open pull requests based on it to the merged pull request's base ("Merging a pull request" § About pull request merges, GitHub Docs, https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/incorporating-changes-from-a-pull-request/merging-a-pull-request, read 2026-12-29). It does not say which deletions count, and the test shows gh's does not. Moving each stacked pull request first keeps it open whichever way the branch is deleted.

GitHub's **Automatically delete head branches** setting ("Managing the automatic deletion of branches", GitHub Docs, https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-the-automatic-deletion-of-branches, read 2026-12-15) would delete the branch whoever merges, but only where someone turned it on, and the merging agent does not control it; so the rule does not rely on it.

**When to revisit:** when a repository needs a merged branch kept, such as one a release is cut from; or when gh's `--delete-branch` moves stacked pull requests itself.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:repository-routing` § When and Where to Push states the rule, and the scaffold's `CLAUDE.md` template says it beside "Never merge into the default branch".
- An engine may give an agent one command that does the three points for it, and cite this Decision for the rule.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
