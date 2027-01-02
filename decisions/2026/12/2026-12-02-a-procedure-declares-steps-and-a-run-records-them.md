---
decision_uuid: 07fe331f-ee4b-4675-9537-a35bb80221bc
decision_slug: 2026-12-02-a-procedure-declares-steps-and-a-run-records-them
title: "A procedure declares its steps, and a run records each one"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-02
concerns: [session-conduct, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [da5c65098fce506c99e46bda0730e2cad24755c8, 5903f34815353606e49736009b6df79f1515201b]}
---

# A procedure declares its steps, and a run records each one

## Challenge Statement

A stop guard is needed soon (`decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work`): a hook that keeps a session from ending while it still owes work, and names that work. Its first condition is a started procedure with steps left. A release runbook already shows the shape: its steps carry a state (`pending`, `live`, `failed`, `not-attempted`), a skip reason from a closed list, and an `after:` order, and a Stop hook blocks on any started release, whichever session started it. Other engines will need the same guarantee for work that is not a release, and running a sequence of steps (in order, in parallel, on a schedule) is a capability many engines need. Without a kernel notion of a procedure, a guard would either know only releases or invent procedures inside itself, and each engine that runs steps would define its own.

## Decision

Procedures are kernel data: a procedure declares its steps, the states it names mapped to `done` or `skipped`, and its skip reasons; a step may hold branches, a repeat or a per-item list of steps, and items may be appended to a per-item list while the run proceeds, each with the session that appended it and when, the items already listed staying as they are; a procedure extends one other by slug without redeclaring what it inherits; and every step can always be closed. A run is an event, named by its start and its UUID, recording only what was decided or carried out; a session owes the open steps of the runs it started and of the items it appended, and an unreadable run is owed by every session. `engine-procedure` writes runs and lists what is owed. A run, as an event, carries no `title` (`decision:2026-11-25-document-header-and-identity-fields`). A release maps onto a procedure: `live` and `failed` are `done`, `not-attempted` is `skipped`.

The full standard: `artifact-types/registry.md` § Procedure and Procedure Run.

## Rationale

Procedures are a shared capability: engines pull in a baseline procedure and extend it, and an engine's procedure changes with the baseline rather than drifting from a copy. The stop guard is their first consumer, so the kernel defines them now, at the minimum the guard needs, and grows them as uses arrive. A general guard that reads stated conditions, the first being a procedure's open steps, serves releases and every other obligation, provided it keeps what a release needs; this design keeps each of those needs.

The stop guard needs three things from a procedure: which steps are still pending, in what order, and whose run it is. A declared outcome per state gives it the first without knowing any procedure's own words, so a release keeps `live` and `not-attempted` and another procedure keeps its own; a fixed set of kernel states would have forced renames and left no procedure able to say what done means for it. `after` gives the order. The session that started a run gives the third, so no session is blocked by another session's release. Requiring a `done` state, a `skipped` state and a skip reason means a session can always close a step honestly, which the guard's promise of a legitimate way to end depends on. Extension by slug lets a shared procedure live once and each engine add its own steps without copying it; refusing redeclaration keeps a state or reason from meaning two things down a chain. A YAML file with no prose follows the run log's precedent (`artifact-types/registry.md` § Run Log). A step left unrecorded counts as pending, so starting a run needs no step list copied into it.

Procedures will inevitably need branching steps, repeating steps and steps run once per item, so the kernel supports them from the start rather than retrofitting them once procedures depend on a flat list. The three structures cover those needs with one shape: each is a step that holds steps, so the stop guard's question stays the one it asks of a plain step (is it closed?) and nesting needs no further rule. Jumps between flat steps would make what is owed depend on the path taken, which the guard could not read from the declaration, and would give per-item runs no place; sub-procedures run by reference would split one piece of work across many linked run files. The run records only what was decided or carried out, each under the step it belongs to, so what is owed is always computed from the declaration and the run, and nothing is copied into a run at its start.

Every run must be told apart from every other, and two runs of one procedure started in the same minute were not. A run is told apart by its UUID, which it already carried, rather than by a second identifier: the time-ordered class stays (runs are sorted and searched by when they started), the name's leading time serves a reader scanning the directory, and the UUID in the name makes two runs' files distinct wherever they were started, without a lock or a counter. A counter or seconds after the minute would collide when two worktrees' runs merge.

A procedure may process a list whose full set of items is not known when it starts and grows while it is processed: the pages a crawl finds, the findings a review raises. Appending keeps what the guard relies on: items already listed, and what is recorded for them, never change, so work done is never undone or hidden, and each appended item is owed until its steps close, so a growing list can never let a session end with work outstanding. Recording which session appended an item, and when, says why the list grew and holds that session to the items it added, even in a run another session started.

**When to revisit:** if a branch must be chosen by a condition the tool evaluates rather than one the session records; if an item must be removed from a list once begun; when a standard module ships procedures; if a run must be handed from one session to another.

## Options Considered

### Procedures and runs as kernel data, with a declared outcome per state (chosen)

Procedures and their runs are YAML files the kernel defines and lints; each procedure maps the states it names to `done` or `skipped`, and a run records each step's state.

**Advantages**

- The guard reads any procedure through three outcomes; each procedure keeps its own words.
- Shared procedures live once and are extended, not copied, so an engine's procedure follows the baseline as it changes.
- One guard serves releases and every other procedure, so the behaviour has one home.
- A session can always close a step honestly, by a `done` state or a `skipped` state with a reason.
- Only a session's own runs hold it, so one session's release never blocks another.

**Disadvantages**

- Two new files to learn, and a third tool beside lint and the document tool.

### A fixed set of step states in the kernel

Every procedure uses `pending`, `done`, `failed`, `skipped`.

**Advantages**

- Nothing to declare.

**Disadvantages**

- A release's `live` and `not-attempted` would have to be renamed, and a procedure could not say what "done" means for it.

### A run's name: its start, then its UUID (chosen)

**Advantages**

- Unique wherever the run starts, in one checkout or in worktrees whose runs later merge, with nothing to coordinate.
- Uses the run's existing identity, not a new one, and keeps runs sorted by start.

**Disadvantages**

- A long file name.

### A run's name: a counter, or seconds, after the minute

**Advantages**

- A short name.

**Disadvantages**

- Two worktrees each take the same counter, and their runs collide when they merge; seconds still collide.

### Structures as steps that hold steps (chosen)

`branches`, `repeat` and `for_each` on a step, each holding a list of steps, nesting freely.

**Advantages**

- Supports branching, repetition and per-item runs now, before procedures that need them are written as flat lists.
- One rule for being closed at every depth; the declaration stays plain data lint can check.
- What is owed is computed from the declaration and the run, so the guard can always name it.

**Disadvantages**

- A run's recorded steps nest, and a step inside one is named by a path.

### Items may be appended while the run proceeds (chosen)

A per-item list is recorded once; further items are appended to it at any time, each recorded with the session that appended it and when.

**Advantages**

- Serves a list whose items are found while it is processed, without a second run or a step that cannot close.
- Items already listed, and their recorded steps, stay fixed, so recorded work is never lost.
- Each appended item is owed until its steps close, by the run's starter and by the session that appended it, so the guard still names everything outstanding.

**Disadvantages**

- A step closed once may open again when an item is appended after every earlier item closed.

### The list is fixed once any item has recorded work

**Advantages**

- What a per-item step owes is settled when its first item begins.

**Disadvantages**

- A list that grows while it is processed has no place: its later items need another run, or are left unrecorded and unowed.

### Jumps between flat steps

Steps stay one list; a step names the step to go to next by its outcome, or the earlier step to loop back to.

**Advantages**

- No nesting.

**Disadvantages**

- What is owed depends on the path taken through jumps, so the guard cannot read it from the declaration; per-item runs have no place.

### Sub-procedures run by reference

A structure names another procedure, and the run starts a run of it for each branch, repetition or item.

**Advantages**

- Each part reusable on its own.

**Disadvantages**

- Many run files for one piece of work, linked across files; a run owed by a session would depend on runs it did not start by name.

### Defer branching, repetition and per-item steps

Procedures start as flat lists, and structures are added when a procedure first needs one.

**Advantages**

- Less to build and review now.

**Disadvantages**

- Procedures will need them; adding them later changes the shape of procedures and runs already written, and procedures written meanwhile work around the gap.

### Keep procedures inside the stop guard

The stop guard holds each engine's procedures, their steps and their states itself, and no procedure kind exists.

**Advantages**

- One less concept.

**Disadvantages**

- The guard would have to know each engine's procedures; the next consumer of a procedure (a report, a reminder) would re-derive them.
- Engines could not pull in and extend a shared procedure.

### A stop guard for releases only

The kernel's guard checks releases only, as an engine's release guard does.

**Advantages**

- Nothing to generalize; the release guard already works.

**Disadvantages**

- Every other obligation a session should finish needs a guard of its own, so one behaviour gets several homes that drift.

## Consequences

- The stop guard (`decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work`) builds its first condition on `open --session-id`'s query: the runs a session started that still owe a step, a branch, items or a repetition, the open steps of items it appended to other runs, and every run file that cannot be read; each obligation names the step's path and the command that closes it.
- An engine with a release runbook moves it onto a procedure and its runs when it adopts the kernel's guard; its release step forms stay its own.
- The kernel declares no procedure of its own yet. When one is shared by every engine, it goes in the kernel's `procedures/` and the wheel carries it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
