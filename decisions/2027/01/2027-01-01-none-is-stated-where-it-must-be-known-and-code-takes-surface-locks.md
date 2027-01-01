---
decision_uuid: 0b285400-a11b-42a1-aa52-4d4cd51a3bd1
decision_slug: 2027-01-01-none-is-stated-where-it-must-be-known-and-code-takes-surface-locks
title: "None is stated where it must be known, and code takes the surface locks a record states"
record_schema_version: 1
scope: repository
decided_on: 2027-01-01
concerns: [vocabulary, session-conduct]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:46:36Z"}
related_records:
  - {record_kind: guideline, record_uuid: 3e81f040-7705-4ef7-bfac-20cf26673242, record_title: "The Standard for a Record Kind"}
  - {record_kind: guideline, record_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661, record_title: "Session Conduct"}
  - {record_kind: pattern, record_uuid: 468a30b3-9292-499c-8a80-7e8e0fd3a1e8, record_title: "An Exclusive Surface Lock"}
related_paths: [src/convergence_engine_kernel/surface_locks/cli.py, src/convergence_engine_kernel/surface_locks/locks.py, tests/test_surface_locks.py]
---

# None is stated where it must be known, and code takes the surface locks a record states

## Challenge Statement

A record carries only the fields it uses (`artifact-types/registry.md` § The Record Header, 9), so a field left out says nothing was stated. For most fields that is all a reader needs. For a few it is not: a reader must tell "considered, and none" from "never considered", and a missing field cannot say which. The kernel had no rule for those fields.

The career development engine met both halves of the problem (`standards-driven-ai/career-development-convergence-engine` at commit `4fcdf76`). Its lint required every process to carry `locks:`, and all seven of its processes held `locks: []`. In `processes/release-runbook.md` the comment beside that `[]` said each surface's process takes its own lock, which is delegation, not none; in `artifact-types/standard-types.md` § Interview Module an empty filter meant the module serves every type, the opposite of how an empty list reads. One form carried three meanings, and only comments told them apart. No tool read `locks:` either (its only use in `tooling/src/` was the list of required keys), so sessions took each lock by following the engine's `pattern:exclusive-surface-lock` by hand. The field described a duty no code carried out.

A surface lock is not one engine's concern. Any engine whose work changes a place outside every repository (a profile, a site, a settings page) can have two sessions change it at once, and worktrees protect only repositories. The maintainer ruled that the general rule on stating none, and the surface lock with its tool, are the kernel's, and that the career development engine cites them.

## Decision

1. **Where "none" and "not yet considered" must be told apart, the field is required and takes an explicit `none`**, never an empty value. A kind declares such a field required, and its values include `none` stated as a value (`guideline:record-kind-standard` § What Every Kind Meets, 8). Every other field that may hold nothing is optional and is left out when it does.
2. **A record that carries out work on a surface states its locks** in `locks:`, holding `none` or a list of distinct surface names, as `pattern:exclusive-surface-lock` shapes it. A kind whose records change surfaces declares `locks:` required under item 1.
3. **Code takes the locks.** `engine-surface-lock` reads a record's `locks:` and takes every lock it names or none, in the git common directory of the repository the work is done in; it releases only its own session's locks, reports a busy or stale lock to the member and never deletes one. The pattern states the steps and the lock file; `guideline:session-conduct` § Running Work tells a session to apply it.

## Rationale

The perspective that decided this is that a field should say one thing, in a form a tool can check. A missing field is absent, and "none" is a value. The software-design engine's data rule says the same: "Absence is not zero: missing data is absent, never a sentinel" (§ Data in `guidelines/data-contracts-and-validation.md` of `standards-driven-ai/software-design-convergence-engine` at commit `a8fc302`). An empty list standing for none is such a sentinel, and it is the one form that already carried three meanings in practice. An explicit `none` is checkable, says one thing, and survives tools that drop empty values. Making the field required is what lets a missing value be caught at all; the kernel's typed fields already refuse an empty list (`FIELD_VALUE`), so the rule needs a kind's declaration, not a new check.

`locks:` is the field where the difference matters most: a record that changes a surface and leaves its lock unstated lets two sessions change that surface at once, and a missing key cannot tell "takes none" from "never thought about it". Stating the field is not enough while sessions take the locks by hand, because what a record states and what a session takes can then drift apart unnoticed. A tool that reads the field and takes exactly what it names closes that gap. Taking all or none keeps a session from holding one surface while it waits on another. Never deleting a stale lock keeps the tool from guessing whether its holder still runs, which only a member can tell. The lock lives in the git common directory so every worktree of the repository on one machine sees it and nothing commits it.

The tool belongs to the kernel because every engine whose work touches surfaces needs it unchanged, and a copy per engine would drift.

**When to revisit:** when sessions on different machines come to change one surface, since a lock in a git directory covers one machine only; or when another field comes to drive a tool where a missing value could hide an unsafe oversight, which then takes an explicit `none` under item 1.

## Options Considered

### A required field with an explicit none, and a kernel tool that takes the locks (chosen)

Item 1 for every field that must tell none from not considered; `locks:` under it; `engine-surface-lock` and the pattern in the kernel.

**Advantages**

- One form for "none" wherever it must be known, checkable by the kind's declaration.
- What a record states is what a session takes, in every engine alike.
- One implementation of the lock, tested once, rather than one per engine.

**Disadvantages**

- A kernel tool more, and engines take it only when they move their kernel pin.
- A kind author must decide, per field, whether it is one that must tell none from not considered.

### Leave every field optional, with absence meaning none

Treat `locks:` as any other optional field, and let a reviewer judge whether a record that touches a surface names its lock.

**Advantages**

- One rule for every field, with nothing to decide per field.

**Disadvantages**

- A record that should lock a surface and one that need not look the same; the gap is found, if at all, by a reviewer's reading.
- It treats absence as a value, against the rule that absence is not zero.

### Keep the locks as a stated duty, taken by hand, in each engine

Require `locks:`, and leave each engine's sessions to take the locks by following its own pattern.

**Advantages**

- No kernel tool.

**Disadvantages**

- What a record states and what a session takes can drift apart, and nothing notices.
- Each engine that changes surfaces writes its own pattern, and they diverge.

## Consequences

- `guideline:record-kind-standard` § What Every Kind Meets gains item 8, and `artifact-types/registry.md` § The Record Header, 9 points to it.
- `pattern:exclusive-surface-lock` is added, and `registry:patterns` lists it. `guideline:session-conduct` § Running Work gains item 5.
- `engine-surface-lock` is added, with a `surface-lock` task in the kernel's Taskfile and the engine repository template's; engines receive it when they move their kernel pin.
- The career development engine cites the pattern and the tool in place of its own, and takes them up at its kernel migration.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
