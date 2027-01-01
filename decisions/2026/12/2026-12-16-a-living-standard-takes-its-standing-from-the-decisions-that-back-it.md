---
decision_uuid: d71a421a-2164-481c-a0cf-3ff965078097
decision_slug: 2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it
title: "A living standard takes its standing from the Decisions that back it"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-16
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: 23e42655-b1ef-4393-b86f-00c5767d0016, document_title: "Living documents store a status named for its vocabulary; a sealed record's standing is computed", section: Decision}
  - {document_kind: decision, document_uuid: 92064267-dff4-4e70-ae32-72ef53664238, document_title: "A draft at merge is a warning; the document migration runs once, before release, with no exception to edit sealed records", section: Decision}
---

# A living standard takes its standing from the Decisions that back it

## Challenge Statement

A living standard (a guideline, a pattern, a principle, a checklist, a registry that is not an index) and a standard module's manifest stored `standing: draft` until someone set it to `active` by hand after ratifying the Decisions behind it (`guideline:members-and-grants` § Grants, once item 7). `DRAFT_AFTER_RATIFICATION` warned when that step was missed, so the stored value was a copy of what the Decisions' marks already said, kept in step by hand. The copy drifted: two guardrails in one engine and twenty-seven files in the standards repository stored draft though every Decision behind them was ratified, and a repository pinned before the warning existed was never told. No tool filtered, refused or blocked on the stored value; it was a label.

A sealed record's standing is already computed from its mark and the default branch (`decision:2026-11-26-status-fields-are-named-per-vocabulary`). Nothing stopped a standard from merging with no Decision behind it except `STANDARD_BACKED`, which a repository's configuration or a waiver could lower.

## Decision

1. **A living document never stores `draft`.** It stores where it stands once in force: `active`, `superseded` or `retired` (`registry:standings`). A standard module's and a bundle's manifest likewise. A stored draft is refused (`STORED_STANDING`), and `engine-migrate` turns one into `active` (`living-records-store-no-draft-standing`, `manifests-store-no-draft-standing`).
2. **Whether an active standard is in force is computed**: it is draft while none of the Decisions it names is ratified, and in force once one is (`standings.living_standing`). The context tool shows the computed standing.
3. **The manual step and its warning go.** Ratifying a Decision is all it takes to bring what it backs into force: `DRAFT_AFTER_RATIFICATION` and `guideline:members-and-grants` § Grants item 7's step are removed. Templates start `active`.
4. **A standard never merges without a Decision that backs it.** `STANDARD_BACKED` fails closed: no configuration lowers it and no waiver covers it.
5. **A standard is in force part by part.** A Decision's entry in a standard's header may name, in `backs_section`, the heading of the part it backs; an entry naming none backs the whole standard. A part named by its own Decisions is in force once one of them is ratified, and draft until then, whatever the rest of the standard stands at; a heading under a named part takes that part's standing, and every other part takes the standard's own (`standings.part_standings`). `STANDARD_BACKED` checks each part: every `backs_section` names a heading of the standard, and where no Decision backs the whole standard, every top-level part is named by one. The context tool's `show` lists each named part with its standing. Principles and module manifests stay outside `STANDARD_BACKED`.
6. **What a Change adds is draft until the Change is marked.** A document a Change adds is in force once the Change carries its sign-off and reaches the default branch; until then it is draft by computation (`CHANGE_UNSIGNED` reports the Change), and nothing stores it.

This revises `decision:2026-11-26-status-fields-are-named-per-vocabulary` (a living document's stored `draft`) and `decision:2026-11-27-drafts-warn-at-merge-and-no-migration-edits-sealed-records` (the warning at merge, which the computation replaces).

## Rationale

The stored draft was a second home for a fact the marks hold: one home per fact means it is computed where it is read. Computing it removes a manual step and the drift it caused, and the warning that existed only to repair that drift. A standard backed by an unratified Decision is still visibly not in force, so nothing the stored value told a reader is lost. Work not ready to merge stays on its branch, where the branch is the draft. Blocking a standard with no Decision, with no way to lower it, keeps every standard explainable by the record of why it is shaped as it is.

A standard is in force once any Decision it names is ratified, rather than all of them: a standard revised by a new, unratified Decision keeps the force its earlier Decisions gave it.

**When to revisit:** when a standard needs to merge to the default branch and stay out of force with no Decision behind it, or when a reader needs to tell which parts of a standard an unratified revision changes.

## Options Considered

### Compute a living standard's standing from its backing Decisions (chosen)

A living document stores only standings that hold once in force; draft is computed from the marks of the Decisions it names.

**Advantages**

- One home for whether a standard is in force: the marks, which are signed and never edited.
- No manual step at ratification, and no warning to repair a stored copy; the twenty-nine stale drafts become correct by migration.
- The same rule as a sealed record's computed standing.

**Disadvantages**

- A standard merged with an unratified Decision behind it reads as draft wherever it is read, which needs the index of Decisions at hand; lint and the context tool have it.

### Keep the stored draft and its warning

**Advantages**

- No migration, and no change to the vocabulary.

**Disadvantages**

- The stored copy keeps drifting, as it already had in twenty-nine places, and every ratification keeps a manual step.

## Consequences

Every repository moving its kernel pin runs `engine-migrate`, which turns each stored draft into `active`. Copied templates in engines are refreshed with the pin move. `STANDARD_BACKED` can no longer be lowered or waived; no repository lowered or waived it. Engine and standard-module documents already backed by ratified Decisions read as active with no further edit.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
