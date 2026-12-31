---
decision_uuid: d5f39400-7bfb-4a44-839b-d92a7a35fa8d
decision_slug: 2026-11-25-the-kernel-is-pinned-by-commit-until-open-sourced
title: "Engines pin the kernel by commit until it is open-sourced, then by semantic version"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
cites_decisions:
  - {document_kind: decision, document_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, document_title: "Engines are generated from one scaffold that pins the kernel"}
---

# Engines pin the kernel by commit until it is open-sourced, then by semantic version

## Challenge Statement

Every engine pins the kernel at one commit (`decision:2026-11-25-engines-are-generated-from-one-scaffold`). The kernel is in an early, rapid-development stage: it changes daily, and the engines that pin it are worked on by its own maintainer. A commit says nothing about what changed between two pins, which matters once people other than the maintainer build engines on the kernel and must judge whether an update is safe to take.

## Decision

Until the kernel is open-sourced, engines pin it by commit. Open-sourcing it is the trigger for releasing it under semantic versions (`MAJOR.MINOR.PATCH`), which engines then pin. The work is `backlog:kernel-versioning`.

## Rationale

A version scheme is worth its upkeep when someone who did not watch the commits needs to know whether an update can break their engine, and that first happens when the kernel is open-sourced. Until then the kernel changes daily, every engine that pins it is the maintainer's own, and a commit pin is exact and costs nothing to keep. Releasing versions now would add release work to every change in exactly the stage when changes are most frequent and nobody outside depends on them, while waiting past open-sourcing would leave outside builders with commits they cannot judge. Open-sourcing is therefore the trigger, and commit pins keep the early work fast in the meantime, with dependent pull requests able to pin a kernel commit before it merges.

**When to revisit:** when the kernel is open-sourced, or when an engine outside the maintainer's own pins it.

## Options Considered

### Commit pins now, semantic versions from open-sourcing (chosen)

**Advantages**

- No release overhead during the foundation work, while the kernel changes daily.
- A commit pin is exact: every engine records precisely which kernel it runs on.
- Versions arrive when others first need them to judge an update.

**Disadvantages**

- Until then, moving a pin means reading the commits between.

### Semantic versions now

**Advantages**

- Each pin move says whether it can break.

**Disadvantages**

- Release work on every change while the kernel changes daily and nobody else depends on it.

## Consequences

- `backlog:kernel-versioning` waits on open-sourcing.
- `decision:2026-11-25-a-dependent-pull-request-may-pin-an-unmerged-kernel-commit` applies while commits are pinned.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
