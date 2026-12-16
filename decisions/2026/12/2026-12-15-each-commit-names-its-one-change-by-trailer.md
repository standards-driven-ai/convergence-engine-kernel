---
decision_uuid: 3065a003-846a-4c46-b5d7-f07d11eec8d0
decision_slug: 2026-12-15-each-commit-names-its-one-change-by-trailer
title: "Each commit names its one Change by trailer, chosen by a fixed rule"
record_schema_version: 2
scope: repository
decided_on: 2026-12-15
concerns: [change-control]
decision_form: weighed
extends:
  - {record_kind: decision, record_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, record_title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them"}
  - {record_kind: decision, record_uuid: f380b5b6-3310-4dea-a305-a71944883c33, record_title: "The kernel's record kinds and their fields"}
  - {record_kind: decision, record_uuid: f45700cb-86da-4e86-9b20-7ada6937c433, record_title: "A Change records one change to one thing, split by what it concerns"}
---

# Each commit names its one Change by trailer, chosen by a fixed rule

## Challenge Statement

A Change says why one thing changed, and git holds what changed; the two are joined only if each commit says which Change it belongs to. The maintainer ruled that one commit belongs to one Change, that trailers go on commits and that only a resolving merge carries them (`decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers`); also that a commit with no Change is refused, failing closed, once a repository requires Changes; that a worktree may hold many open Changes; and that the repair is named `add-missing-change-trailers`. Settings are never read from environment variables. What was left open is how a commit is assigned to its Change when several are open, without the person or agent committing having to say so every time.

## Decision

- **Every commit names its one Change** in a `Change-UUID:` trailer, added by the `commit-msg` hook (`engine-record add-change-trailer`) through `git interpret-trailers`. The scaffold and `task install` point git at the repository's hooks (`core.hooksPath`).
- **The rule**, applied in order (`guideline:changes-and-commits` § Which Change a Commit Belongs To): the trailer the message already carries; else the one open Change that claims every claimed path the commit stages (its own record, the records it declares in `covers_records`, its stored `changed_paths`); else the Change selected in this worktree, kept in the worktree's git directory and never committed; else none, which a repository with `changes_required: true` refuses, naming the commands that settle it. A commit whose paths belong to different Changes is refused: split this commit.
- **The rule's edge cases.** A message naming two Changes, or one Change while a staged path is claimed only by other Changes, is refused. Paths claimed alike by several Changes go to the selected one if it is among them, else the commit is refused. Unclaimed paths that would join the one claiming Change while another is selected are refused, so no file is credited to a Change nobody chose. A selected Change no longer open is refused. `engine-record select-change` sets or clears the selection; `engine-record new change` selects what it creates unless given `--no-select`.
- **Merges.** A merge whose tree is git's own clean merge of its parents carries no trailer. Any other merge carries the trailer of each Change whose commits, on either side since the merge base, touched a path it resolved.
- **Repair.** `engine-record add-missing-change-trailers` trailers unpushed commits by the same rule, with `--assign COMMIT=CHANGE` as the explicit choice; it makes them again over the same trees and never rewrites a commit a remote-tracking branch holds.
- **Checks.** `engine-lint commits --base REF` reads a range for pre-push, CI and the steward: `CHANGE_COMMIT_TRAILED`, `CHANGE_TRAILER_RESOLVES`, `CHANGE_HAS_COMMITS` (a Change's commits change more than Change records), `CHANGE_RECORDS_IN_COMMITS`, and `CHANGE_RANGE_UNRESOLVED`, which fails closed.
- **`changes_required`** in `.engine-lint.yaml` turns the refusal on; it is on in a scaffolded engine and off by default elsewhere until each repository is switched on.

## Rationale

The trailer binds a commit to its Change at the moment it is made, so nothing about the link has to be stored on the Change or worked out later. The rule puts the commit's own evidence first: a trailer someone wrote is their choice; a record a Change declares can belong only to that Change, or the Change's declaration and its commits would disagree (`CHANGE_RECORDS_IN_COMMITS`); and only for paths nobody claims does the worktree's selection decide. Each step is read from git and the worktree, never from the environment, so two runs over the same state give the same answer. Refusing a commit that spans Changes keeps "one commit, one Change" true at the source rather than repairing it afterwards.

A clean merge adds no work of its own, so naming a Change on it would credit a Change with nothing; a resolving merge does work, and that work belongs to the Changes whose paths it reconciled. Comparing the merge's tree with git's own merge of its parents tells the two apart without trusting the message.

**When to revisit:** when a host offers no way to keep trailers through its merge methods; when sessions routinely meet refusals the rule could have settled; when paths outside records need claiming before the first commit (a paths field where squash is off).

## Options Considered

### Explicit trailer, then claims, then the worktree's selection (chosen)

**Advantages**

- Deterministic from the commit's own state; no setting read from the environment.
- A record declared by one Change can never be committed under another.
- A session working on one Change at a time selects it once and commits normally.

**Disadvantages**

- A file no Change claims goes with the selected Change; a session working on two Changes at once must name the Change or select it before each commit.
- Each commit runs the kernel's tool once, which costs a second or two.

### The worktree's selection only

**Advantages**

- Simplest to state and to build.

**Disadvantages**

- A record declared by another open Change is silently committed under the selected one, and the disagreement surfaces only in review.

### Asking on every commit

**Advantages**

- Never guesses.

**Disadvantages**

- An agent committing many times pays the question each time, and a scripted commit has nobody to ask.

## Consequences

- The kernel and every scaffolded engine carry `.githooks/commit-msg`; `engine-record` gains `add-change-trailer`, `add-missing-change-trailers` and `select-change`, and `new change` selects the Change it creates.
- `engine-lint` gains a `commits` subcommand and its checks; the steward and CI run it over each pull request, and over each push to the default branch with `--default-branch`.
- Switching `changes_required` on in every repository is a later step, once this is merged and pinned.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
