---
pattern_uuid: 468a30b3-9292-499c-8a80-7e8e0fd3a1e8
pattern_slug: exclusive-surface-lock
title: "An Exclusive Surface Lock"
record_schema_version: 2
scope: repository
standing: active
pattern_type: repeatable-procedure
related_paths: [src/convergence_engine_kernel/surface_locks/cli.py, src/convergence_engine_kernel/surface_locks/locks.py]
governed_by:
  - {record_kind: decision, record_uuid: 0b285400-a11b-42a1-aa52-4d4cd51a3bd1, record_title: "None is stated where it must be known, and code takes the surface locks a record states"}
---

# An Exclusive Surface Lock

## Applies To

How a session holds a surface while it changes it, so that no two sessions on one machine change the same surface at once. A surface is a place outside every repository that work changes: a profile, a site, a settings page, an account. Worktrees keep parallel sessions apart in a repository; nothing keeps them apart on a surface, where two sessions changing it together leave it in a state neither recorded. The record that carries out the work (an engine's process, a procedure) states the surfaces it locks in `locks:`, and the session applies these steps whenever it runs that record. `engine-surface-lock` carries them out, so what a record states is what is taken. Why: `decision:2027-01-01-none-is-stated-where-it-must-be-known-and-code-takes-surface-locks`.

## Shape

### The Steps

1. **The record states its locks.** `locks:` is required on every record a kind gives it to, and holds `none` or a list of distinct surface names, each lowercase words joined by hyphens and never `none`. An empty list, a missing key or any other value is refused: a record that takes no lock says so.
2. **Take every lock, or none**, before the first change to any surface: `engine-surface-lock --root <repository> take --record <file> --session-id <id> [--mode <mode>] [--max-duration-minutes <n>]`. `--root` is the repository the work is done in (a workspace, for a member's surfaces). The tool creates each surface's lock file only if none exists, whole in one step; on the first one already held it removes those it just took and takes nothing.
3. **Busy.** A lock younger than its `max_duration_minutes` is held by another session: stop, and tell the member which session holds it and for what (the tool prints it, and exits 1).
4. **Stale.** A lock older than its `max_duration_minutes`, or a file that is not a lock's shape, is reported to the member with its contents and never deleted: only the member can tell whether its holder still runs.
5. **Hold.** Change the surfaces. Never wait on one surface's lock while holding another's.
6. **Release** once the record's postconditions are verified, and on failure once each surface is back in a known state: `engine-surface-lock --root <repository> release --record <file> --session-id <id>`. It removes only this session's locks; one another holder has stays, and is reported (exit 1).
7. **List** every lock held, busy or stale: `engine-surface-lock --root <repository> list`.

A record stating `locks: none` takes and releases nothing. An argument or a record the tool cannot use exits 2, taking nothing.

### The Lock File

`{git common directory}/engine-surface-locks/{surface}.lock` in the repository `--root` names. The git common directory is shared by every worktree of that repository on the machine, and git never commits it. Its fields, in order:

| Field | Holds | Present |
| --- | --- | --- |
| `session_id` | The session holding the lock | Always |
| `record` | The record carried out, cited `{kind}:{slug}` from its `{kind}_slug` field (its path when it has none) | Always |
| `acquired_at` | When it was taken, in UTC | Always |
| `max_duration_minutes` | How long the work may reasonably run; older, the lock is stale. Default 60 | Always |
| `mode` | The record's mode being run | Only when one was named |

Sessions on different machines against one surface are not covered.

## Example

A process that changes two surfaces states them:

```yaml
locks: [profile, site-bio]
```

The session takes both before its first change, and `profile.lock` reads:

```yaml
session_id: 0190f3c2-7d1a-7b2e-9c4d-5e6f7a8b9c0d
record: process:update-profile
acquired_at: 2026-12-28T10:00:00Z
max_duration_minutes: 60
mode: quiet
```

## Conformance Question

> Does the session take every lock the record's `locks:` states through `engine-surface-lock take` before its first change to a surface, stop without changing anything when a lock is busy or stale, and release only its own locks once the surfaces are in a known state?
