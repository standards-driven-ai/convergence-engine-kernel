---
decision_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0
decision_slug: 2026-12-15-each-commit-names-its-one-change-by-trailer
title: "Each commit names its one Change by trailer, chosen by a fixed rule"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-15
concerns: [change-control]
decision_form: weighed
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {document_kind: decision, document_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, document_title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them"}
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
  - {document_kind: decision, document_uuid: f45700cb-86da-4e86-9b20-7ada6937c433, document_title: "A Change records one change to one thing, split by what it concerns"}
---

# Each commit names its one Change by trailer, chosen by a fixed rule

## Challenge Statement

A Change says why one thing changed, and git holds what changed; the two are joined only if each commit says which Change it belongs to. The ruling set that one commit belongs to one Change, that trailers go on commits and that only a resolving merge carries them (`decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers`); also that a commit with no Change is refused, failing closed, once a repository requires Changes; that a worktree may hold many open Changes; and that the repair is named `add-missing-change-trailers`. Settings are never read from environment variables. What was left open is how a commit is assigned to its Change when several are open, without the person or agent committing having to say so every time.

## Decision

- **Every commit names its one Change** in a `Change-UUID:` trailer, added by the `commit-msg` hook (`engine-document add-change-trailer`) through `git interpret-trailers`. The scaffold and `task install` point git at the repository's hooks (`core.hooksPath`).
- **The rule**, applied in order (`guideline:changes-and-commits` § Which Change a Commit Belongs To): the trailer the message already carries; else the one open Change that claims every claimed path the commit stages (its own record, the documents it declares in `covers_documents`, its stored `changed_paths`); else the Change selected in this worktree, kept in the worktree's git directory and never committed; else none, which a repository with `changes_required: true` refuses, naming the commands that settle it. A commit whose paths belong to different Changes is refused: split this commit.
- **An ambiguous assignment is refused**, and no file is credited to a Change nobody chose; the cases: `guideline:changes-and-commits` § Which Change a Commit Belongs To. Among them: a commit whose paths one Change claims, made while another Change is selected in the worktree, is refused, naming the claiming Change and how to commit under it, rather than credited to the claiming Change.
- **Merges.** A merge whose tree is git's own clean merge of its parents carries no trailer. Any other merge carries the trailer of each Change whose commits, on either side since the merge base, touched a path it resolved.
- **Repair.** `engine-document add-missing-change-trailers` trailers unpushed commits by the same rule, with `--assign COMMIT=CHANGE` as the explicit choice; it makes them again over the same trees and never rewrites a commit a remote-tracking branch holds. A signed commit is signed again with the key git is configured to sign with, and where git cannot sign, the repair is refused and nothing is rewritten; re-signing was chosen over accepting the lost signature and deferring it.
- **Checks.** `engine-lint commits --base REF` reads a range for pre-push, CI and the steward: `CHANGE_COMMIT_TRAILED`, `CHANGE_TRAILER_RESOLVES`, `CHANGE_HAS_COMMITS` (a Change's commits change more than Change records), `CHANGE_DOCUMENTS_IN_COMMITS`, and `CHANGE_RANGE_UNRESOLVED`, which fails closed.
- **`changes_required`** in `.engine-lint.yaml` is on by default; a repository is affected when it moves its kernel pin to one with this support, and the pull request that moves it installs the hooks and records its first Change.

## Rationale

The trailer binds a commit to its Change at the moment it is made, so nothing about the link has to be stored on the Change or worked out later. The rule puts the commit's own evidence first: a trailer someone wrote is their choice; a document a Change declares can belong only to that Change, or the Change's declaration and its commits would disagree (`CHANGE_DOCUMENTS_IN_COMMITS`); and only for paths nobody claims does the worktree's selection decide. Where the selection and a claim disagree, the session meant one Change and the paths say another; crediting the claiming Change would be a wrong answer nobody sees, so the commit is refused and the session settles it. Each step is read from git and the worktree, never from the environment, so two runs over the same state give the same answer. Refusing a commit that spans Changes keeps "one commit, one Change" true at the source rather than repairing it afterwards.

A clean merge adds no work of its own, so naming a Change on it would credit a Change with nothing; a resolving merge does work, and that work belongs to the Changes whose paths it reconciled. Comparing the merge's tree with git's own merge of its parents tells the two apart without trusting the message.

**When to revisit:** when a host offers no way to keep trailers through its merge methods; when sessions routinely meet refusals the rule could have settled; when paths outside documents need claiming before the first commit (a paths field where squash is off).

## Options Considered

### Explicit trailer, then claims, then the worktree's selection (chosen)

**Advantages**

- Deterministic from the commit's own state; no setting read from the environment.
- A document declared by one Change can never be committed under another.
- A session working on one Change at a time selects it once and commits normally.

**Disadvantages**

- A file no Change claims goes with the selected Change; a session working on two Changes at once must name the Change or select it before each commit.
- Each commit runs the kernel's tool once, which costs a second or two.

### The worktree's selection only

**Advantages**

- Simplest to state and to build.

**Disadvantages**

- A document declared by another open Change is silently committed under the selected one, and the disagreement surfaces only in review.

### Asking on every commit

**Advantages**

- Never guesses.

**Disadvantages**

- An agent committing many times pays the question each time, and a scripted commit has nobody to ask.

## Consequences

- The kernel and every scaffolded engine carry `.githooks/commit-msg`; `engine-document` gains `add-change-trailer`, `add-missing-change-trailers` and `select-change`, and `new change` selects the Change it creates.
- `engine-lint` gains a `commits` subcommand and its checks; the steward and CI run it over each pull request, and over each push to the default branch with `--default-branch`.
- Each repository meets the requirement in the pull request that moves its kernel pin (`backlog:changes-required-in-every-repository`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
