---
decision_uuid: 1edf21d6-2e14-48eb-804a-0cd3cc0d85e1
decision_slug: 2026-11-25-a-dependent-pull-request-may-pin-an-unmerged-kernel-commit
title: "A dependent pull request may pin an unmerged kernel commit"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# A dependent pull request may pin an unmerged kernel commit

## Challenge Statement

Every engine and the steward pin the kernel at one commit (`decision:2026-11-25-engines-are-generated-from-one-scaffold`). In this early, rapid-development stage a kernel change is often needed by work in an engine the same day. Only the maintainer merges, so waiting for each kernel pull request to merge before the engine's work can move means a merge in the middle of every round, and both repositories stall meanwhile. Pinning a branch commit has its own risk: if the kernel branch is squash-merged or rebased and then deleted, the pinned commit can become unreachable and `uv sync` fails in every engine that pins it.

## Decision

A pull request in a repository that pins the kernel (a dependent pull request) may pin a kernel commit that is not yet merged, only while all of these hold:

1. The dependent pull request stays a **draft** until the kernel pull request merges.
2. The two pull requests reference each other: each description links the other.
3. The kernel pull request is merged with a **merge commit**, never squashed or rebased, so the pinned commit stays reachable.
4. After the kernel pull request merges, the dependent pull request moves its pin to the merged commit if it differs, and only then may it leave draft.

The procedure lives in `guideline:repository-routing` § Pinning an Unmerged Kernel Commit.

## Rationale

The aim is faster work with less friction while the kernel is young, without letting anything unreviewed reach a main line. The draft state does the second part: an unmerged kernel commit never reaches an engine's main line, so nothing merged ever depends on a kernel change that review could still reject. The cross-links let a reviewer of either pull request see the other half of the change. A merge commit keeps the pinned commit in the kernel's history after the branch is deleted, so the lockfile resolves even before the pin is moved, and moving the pin after the merge makes every merged engine pin a commit on the kernel's own line. Together the conditions cost a merge style and at most one more pin move per change, against the alternatives' costs: waiting keeps every pin merged from the start but puts a merge in the middle of every round and holds the engine's work until it happens, and copying the kernel change into the engine avoids an unmerged pin only by giving one fact two homes that drift. The arrangement is safe for the early stage, when same-day dependencies are common; it is revisited when an engine's main line must pin only released kernel commits.

**When to revisit:** when the kernel publishes releases (an engine then pins a release, not a commit), or when an engine leaves the rapid-development stage and its main line must only ever pin released kernel commits.

## Options Considered

### Pin the unmerged commit, under the four conditions (chosen)

**Advantages**

- Kernel and engine work move in parallel, so a round is not interrupted to merge a kernel pull request before the engine's work can continue.
- Nothing merged in an engine depends on unreviewed kernel content, because the dependent pull request cannot leave draft until the kernel's has merged.
- Each pull request names the other, so a reviewer of either sees the whole change.
- The pinned commit stays reachable after the kernel branch is deleted, so `uv sync` keeps working at every step.

**Disadvantages**

- The kernel must be merged with a merge commit, never squashed or rebased.
- A pin may need a second move after the merge, and the dependent pull request is checked once more.
- If review rejects or changes the kernel pull request, the dependent pull request built on it must be reworked.

### Wait for each kernel merge before any dependent work

**Advantages**

- Every pin is a merged commit from the start.

**Disadvantages**

- Serialises every cross-repository change behind a review.
- The maintainer must merge in the middle of rounds to unblock work, and the engine's work waits until then.

### Copy the kernel change into the dependent repository until it merges

**Advantages**

- No unmerged pin.

**Disadvantages**

- Two homes for one fact that drift; ruled out by the routing guidance (`guideline:repository-routing` § When Work Needs a Change Elsewhere).

## Consequences

- The kernel's pull requests are merged with a merge commit.
- A dependent pull request lists its kernel pull request and stays a draft until it merges; its pin is checked once more after that merge.
- A pin update (`backlog:kernel-pin-update`) that moves a pin to an unmerged commit follows these conditions.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
