---
decision_uuid: 85728924-906f-4eea-abfd-15272900d664
decision_slug: 2026-12-16-a-kernel-pin-move-refreshes-only-what-the-engine-left-unchanged-and-stops-at-anything-unclear
title: "A kernel pin move refreshes only the scaffold files the engine left unchanged, and stops at anything without a clear path"
record_schema_version: 1
scope: repository
decided_on: 2026-12-16
concerns: [change-control, repository-structure]
decision_form: weighed
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
related_records:
  - {record_kind: backlog_item, record_uuid: 3da42025-4b58-4100-b6a5-3540106c5562, record_title: "Moving an engine to a newer kernel commit"}
  - {record_kind: guideline, record_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, record_title: "Shapes and Migrations"}
  - {record_kind: decision, record_uuid: d4c9d072-a77e-4299-918e-c32e40c1cdcb, record_title: "Copied record templates take the pinned kernel's guidance on every migration, outside the frozen steps"}
  - {record_kind: decision, record_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, record_title: "Engines are generated from one scaffold that pins the kernel"}
---

# A kernel pin move refreshes only the scaffold files the engine left unchanged, and stops at anything without a clear path

## Challenge Statement

An engine receives kernel changes only when it moves its kernel pin (`decision:2026-11-25-engines-are-generated-from-one-scaffold`). The scaffold writes an engine's hooks, workflow, Taskfile, agent guide, configuration and record template copies once, when the engine is created, and nothing brought them forward afterwards. Each engine moved its pin by hand: it edited the pin, relocked, ran `engine-migrate`, and copied by hand whichever scaffold files it noticed had changed. Kernel changes that live in scaffold files, such as a new hook, never arrived unless someone copied them, and a copy made by hand could overwrite what the engine had changed in the same file. Two things were undecided: how a tool can tell which scaffold files the engine changed, and what a pin move does with an update that has no clear path forward, such as a file both sides changed, or a template section a record's content no longer fits.

## Decision

1. **A pin move is one pull request under one Change**, which declares each record's effect by the versioning test: a shape step, or text moved with its meaning kept, is a correction; a work-line edit that adds, drops or changes what a record says is an alteration, and so is any edit where it is unclear. The steps are: move the pin and relock (`engine-scaffold move-pin`); take `engine-migrate`'s work list; refresh the scaffold files (`engine-scaffold refresh`); run `engine-migrate`; apply the work list; re-run until nothing is left. The harness-neutral skill `migrate-to-kernel-version`, shipped with the kernel, runs them.
2. **Each scaffold file is compared three ways**: as the old kernel writes it, as the engine has it, and as the new kernel writes it. A file the engine left as the old kernel wrote it is rewritten. A file the kernel did not change stays as the engine has it. A file the new kernel adds is written, and one it drops is removed if the engine left it unchanged. A copied record template's guidance lines are not counted as the engine's change.
3. **Anything else is unresolved, and the tool never guesses.** The tool lists it, leaves the file as it is, and exits 4. For a file both sides changed, it writes a proposed three-way merge beside the run, never applied.
4. **The agent delivering the migration settles what it can, checking every change.** It owns delivering the migration, so it answers for every change reaching the repository: the kernel's, and the engine's own that the kernel's must not undo. For each proposal it finds what each side's change was for from the histories, resolves the merge, and applies it only once every change still does what it was for. It asks a person only when in doubt, and then about intent, never about code.
5. **What is left is asked, one question each, and the pin is held.** Each file or work line the agent cannot settle gets a stable ID, listed as a fact in the draft pull request, which carries no questions. The agent asks one question per ID in its report to whoever asked for the migration. The pull request stays a draft until every question is answered. The same holds for a work line the agent cannot apply without choosing between readings.

The rule in full: `guideline:shapes-and-migrations` § Moving the Kernel Pin.

## Rationale

The perspective that decided it is least surprise for the repository's owner. A pin move should change exactly what the kernel changed, never undo what the engine chose, and say plainly where those two collide. The three-way comparison answers "did the engine change this?" from facts already available: the old kernel's templates at the pinned commit, and the engine's identity and resolver cut-off, from which the old rendering is rebuilt. It needs no list to maintain and no new file in every engine. A list of kernel-owned files would overwrite an engine's deliberate change without noticing. A manifest of hashes would be one more file in every repository, and it goes stale whenever someone edits a file by hand. Stopping at an unresolved item rather than choosing keeps the pin move a correction: an agent that picked between two readings would be making an altering change with no one's agreement, which the draft pull request and its listed IDs leave to the owner. The agent that owns delivering the migration knows what each change it carries is for, so it can settle a merge where both changes can hold and check that each went through. Only intent it cannot read from the histories needs the owner, who may not have read the code, so the question is about what a change should achieve. Holding the pin until each question is answered keeps the migration fail-closed.

**When to revisit:** if agents often apply proposals that later prove to have dropped a change; if the old kernel's templates cannot be fetched where pin moves run; or if scaffold files come to carry values the rendering cannot rebuild, so that most files show as changed by the engine.

## Options Considered

### Compare three ways against the old kernel's rendering (chosen)

The tool rebuilds the old kernel's rendering of every scaffold file from the old kernel's templates, fetched at the pinned commit, and the engine's own values. It compares that rendering with the engine's file and with the new kernel's rendering.

**Advantages**

- Exact: it rewrites only files the engine never touched, so no engine change is lost.
- Needs no list of kernel-owned files and no new file in each engine.
- The same rule covers files the kernel adds and files it drops.

**Disadvantages**

- It needs the old kernel commit at pin-move time, fetched by git from the kernel's URL or a clone.
- A file holding a value minted at creation, such as a registry UUID, never matches the rendering, so it is unresolved whenever its template changes, even where the engine changed nothing else.

### Overwrite a declared list of kernel-owned files

The kernel would declare which scaffold files are its own, and every pin move would overwrite them.

**Advantages**

- Simple, with no fetch of the old kernel.

**Disadvantages**

- An engine's change to a listed file is lost without notice.
- The list is one more thing to keep in step with the templates.

### Record a manifest of what the scaffold wrote

The scaffold would write the hash of each file it writes, and a pin move would compare the engine's files with those hashes.

**Advantages**

- No fetch of the old kernel.

**Disadvantages**

- It adds a file to every engine. Engines created before the manifest have none, so their first pin move would have nothing to compare against.
- An edit made without updating the manifest makes the two disagree.

## Consequences

- `engine-scaffold` gains `move-pin` and `refresh`. The kernel ships the skill `migrate-to-kernel-version` in `.kernel-agent-definitions/skills/`, so every repository's harness installs it once the repository is on this kernel. A move onto this kernel from an older one moves the pin by hand, as the skill says, because the older kernel has no `move-pin`.
- `refresh` renders the engine scaffold, so it refuses a repository with no `engine.yaml`. A repository that is not an engine, such as the standards repository, moves its pin with `move-pin` and `engine-migrate` only, until its own scaffold is defined (`backlog:every-repository-on-the-kernel-at-the-next-migration`).
- Generated agent files and harness files are rewritten by their own tools (`engine-review write-reviewers`, `engine-harness install`) in the same pull request, not by `refresh`.
- `backlog:kernel-pin-update` now holds only files unresolved because they hold a value minted when the engine was created.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
