---
decision_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7
decision_slug: 2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers
title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them"
record_schema_version: 2
scope: repository
decided_on: 2026-12-15
concerns: [change-control]
decision_form: directive
extends:
  - {record_kind: decision, record_uuid: f45700cb-86da-4e86-9b20-7ada6937c433, record_title: "A Change records one change to one thing, split by what it concerns"}
---

# One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them

## Challenge Statement

A Change and the commits that carry it must be joined in one direction only, or the join drifts. The maintainer ruled how commits and Changes relate and how merges are treated, and that Changes are required everywhere once their support is built.

## Decision

- **Changes are required everywhere**, workspaces included: `changes_required` is always on by default, and a repository is affected when it moves its kernel pin to one with this support (`backlog:changes-required-in-every-repository`).
- **A commit with no Change is refused, failing closed**, where Changes are required, unless it changes only backlog items and the review battery's run logs. The maintainer: "Are we able to make it so that backlog-only commits and PRs don't need a Change? That seems better." Such a commit needs no trailer, and a pull request made only of such commits records no Change.
- **One commit belongs to exactly one Change; a Change may have many commits.** A commit spanning several Changes is refused: split it.
- **Trailers go on commits.** Each commit names its Change in a `Change-UUID:` trailer; the Change does not list its commits.
- **A clean merge commit carries no trailer.** A merge that resolves conflicts carries the trailer of each Change whose conflicts it resolves.
- How the hook, the repair and the checks apply this: `guideline:changes-and-commits`.

## Rationale

Recording the join on the commit puts it where the work is, at the moment it is made, and leaves git as the one home of which commits a Change has. A clean merge adds no work of its own, so a trailer on it would credit a Change with nothing; resolving a conflict is work, and it belongs to the Changes whose paths it reconciled.

**When to revisit:** when a host's merge methods cannot keep trailers on the commits they land.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- A squash commit, which stands for many commits, is the one commit that may name several Changes, where squash merging is allowed (`decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
