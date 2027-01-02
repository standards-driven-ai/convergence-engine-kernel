---
decision_uuid: 92064267-dff4-4e70-ae32-72ef53664238
decision_slug: 2026-11-27-drafts-warn-at-merge-and-no-migration-edits-sealed-records
title: "A draft at merge is a warning; the document migration runs once, before release, with no exception to edit sealed records"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-27
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
---

# A draft at merge is a warning; the document migration runs once, before release, with no exception to edit sealed records

## Challenge Statement

A draft is useful for documents and for tracking work within a pull request, but it should rarely survive a merge: that takes a rush, some sloppiness or a mistake, or else circumstances unusual enough that someone with authority means to merge it anyway. Nothing caught a draft at merge, and a hard block would stop the intended cases too. Separately, moving existing documents onto the kernel's shape is a migration that edits many sealed records. A standing exception letting a scripted migration edit sealed records once would carry that history into the released repositories, which start from a fresh commit with that history cleared.

## Decision

- Lint warns when a document still marked as a draft is about to merge. A member with the permission may override the warning; it is not a hard block.
- The kernel extraction migrates documents once, before the first merge.
- No standing exception lets a migration edit sealed records. A record is sealed once merged to the default branch with its mark (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`); before that it is still being decided and may be edited and marked again, which this ruling does not restrict. Released repositories start from a fresh history.

## Rationale

Both rulings guard the record history at the moment it becomes lasting, without adding machinery that outlives its need. A draft reaching a merge is almost always a mistake, so it is worth catching; but the rare deliberate case belongs to someone with authority, so the check warns and can be overridden rather than blocking.

The migration onto the kernel's shape is needed once, and it happens before the first merge, while the history it touches will not be released. Because release starts from a fresh commit in fresh repositories, that history is cleared anyway. A standing exception to edit sealed records would keep alive, in the released rules, a permission whose only use is gone, and would write the migration into history that the fresh start otherwise clears. Without the exception, sealed records stay sealed from the first release, and a later migration of sealed records, if one is ever needed, is decided on its own merits.

**When to revisit:** if drafts reach merges often enough that a block is warranted; if a released repository ever needs a migration of sealed records.

## Options Considered

### A warning, one migration before the first merge, no exception (chosen)

Lint warns on a draft at merge, overridable by a member with the permission; the extraction migrates documents once; no rule permits editing sealed records.

**Advantages**

- A draft merged by rush or mistake is caught before it lands.
- The rare intended case is left to someone with authority, who can override.
- Released history starts clean, with no migration edits and no exception to explain.
- Sealed records stay sealed from the first release.

**Disadvantages**

- A warning can be overridden carelessly, so a draft can still merge.
- A later migration of sealed records needs its own Decision.

### A hard block on drafts at merge

Lint fails any merge that includes a draft.

**Advantages**

- No draft ever merges.

**Disadvantages**

- Stops a merge an authorized person intends, who then needs a way around the block.

### A standing one-time migration exception

A rule lets one scripted migration edit sealed records, once.

**Advantages**

- Covers a migration that might be needed after release.

**Disadvantages**

- Carries the migration into history that the fresh release otherwise clears.
- Keeps a permission in force after its only known use has passed.

## Consequences

- `engine-lint` gains a draft-at-merge warning, overridable through a waiver.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
