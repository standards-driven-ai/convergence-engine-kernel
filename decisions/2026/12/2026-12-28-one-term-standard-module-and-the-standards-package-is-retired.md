---
decision_uuid: 88294f26-be96-4ec4-a03b-4eff6c48851d
decision_slug: 2026-12-28-one-term-standard-module-and-the-standards-package-is-retired
title: "One term, standard module: the standards package is retired"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [standard-modules, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, document_title: "Standard modules are selected and composed by each group", part: "what a group selects, composes and adjusts, which this Decision names the standard module"}
  - {document_kind: decision, document_uuid: 0acacf96-bf71-426a-ad1c-008902dc3601, document_title: "A standard is an item of the standards layer, governed by ratified Decisions", part: "the interchangeable unit of the standards layer and its manifest, which this Decision names the standard module and `module.yaml`"}
cites_decisions:
  - {document_kind: decision, document_uuid: 063c559d-026d-4e13-9cac-4caaadcb911a, document_title: "Discipline, standard module and engine"}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 07f8b66f-fcf7-4f50-bdff-f74b8adef425, document_title: "Curated, tested, versioned compositions of standard modules for a purpose"}
---

# One term, standard module: the standards package is retired

## Challenge Statement

The kernel used two terms for the unit of standards a repository selects. `registry:terms` defined `module` (a standard module: a versioned bundle of standards with a manifest, selected and pinned) and `standards-package` (how one group practises a discipline at a point in time, which a group may build by combining standard modules or packages). `decision:2026-11-23-a-standard-is-a-ratified-item-in-the-standards-layer` made the standards package the interchangeable unit with a manifest, `standards-package.yaml`, and `decision:2026-11-25-standard-modules-are-selected-and-composed` ruled how packages are selected, composed and adjusted. What was built is the standard module: its manifest, selection, lock, cache and loader. No standards package, and no `standards-package.yaml`, exists in any repository, yet the word appeared in the kernel's terms, its concerns vocabulary, its routing guideline, its agent guide and its backlog, so a reader met two words for what is, in practice, one thing, and could not tell which a rule meant.

## Decision

1. **One term: standard module.** The unit of standards a repository selects, pins, requires and adjusts is the standard module (`registry:terms`, `module`). `registry:terms` drops the term `standards-package`, and "standards package" is no longer used in the kernel's living documents, tools, templates, scaffold or configuration.
2. **The rulings that named packages hold for standard modules.** A group selects whichever standard modules are relevant to its engine's discipline, any number; may select several together, its own rulings settling conflicts between them, so that each action keeps one ruling standard module; and makes minor adjustments as overrides in its workspace (`guideline:repository-routing` § Selecting, Combining and Overriding Standards).
3. **The concern is renamed.** `registry:concerns`'s `standards-packages` becomes `standard-modules`, and the kernel migration step `concerns-name-standard-modules` rewrites the value in every document's `concerns`, in the kernel and in any repository at its pin move. A value changes, not a key or a type, so no kind's schema version rises. The step also rewrites the `concerns` line of sealed Decisions: `decision:2026-11-27-drafts-warn-at-merge-and-no-migration-edits-sealed-records` keeps migrations off sealed records, but before the first release the foundation-work allowance (`decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence`) permits it, as it permitted the scope migration.
4. **Compositions are deferred.** A curated, tested, versioned composition of standard modules for a purpose, chosen as a whole by a non-specialist, with each module fetched once and shared between compositions, is a backlog item (`backlog:curated-compositions-of-standard-modules`). Its name gets a naming pass when it is built.
5. **Sealed Decisions are renamed in place, slugs included.** Nothing is released yet, so under the foundation-work allowance (`decision:2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence`) the sealed Decisions that said "standards package" say "standard module" in their text and titles, and their titles and slugs move with `engine-document retitle --foundation-work`, which rewrites every citation the kernel holds. This Decision still revises the two that ruled on packages, so the change of ruling keeps its record. So `decision:2026-11-25-standard-modules-are-selected-and-composed` and `decision:2026-11-25-a-workspace-override-narrows-the-kernel-and-adjusts-a-standard-module` take new slugs (`decision:2026-12-28-a-document-is-retitled-by-the-document-tools-and-reslugged-only-before-it-merges`); a sealed Change keeps the title it copied, which lint accepts as a title the record has held, and another repository citing an old slug changes it at its own pin move.

## Rationale

A term earns its place by naming something a reader must tell apart from everything else. The standards package was defined before any standard module existed, as the unit a group would select and compose; the standard module then took that role in full, and the package was never built. Two words for one role make every rule that uses either one ambiguous, and readers and sessions guess differently, which is the variance an engine exists to remove. Keeping the built term and retiring the other leaves the rulings intact, since each one said what a group may do with the unit it selects, and that unit is the standard module.

A group's own composition of standards, which the package also stood for, is a real need but not yet a built thing, so it is recorded as a backlog item with its defined target rather than kept alive as a term with no artifact behind it. Naming it now would fix a word before its shape is known.

Renaming the term in place in the sealed Decisions, rather than leaving it as the record of what was ruled when, is what the foundation-work allowance exists for: before the first release nobody outside the group relies on a sealed Decision's exact words, and a reader who met the retired word there would have to translate it. Keeping the revising Decision as well keeps the reason the unit changed. Slugs move too, since before the first release the document tools can rewrite every citation this repository holds, and the fresh start at release leaves no other copy.

Renaming the concern by a migration step, rather than leaving the old value, keeps one vocabulary value per meaning and lets every repository move in one step at its pin move, as `guideline:shapes-and-migrations` § Migrating asks.

**When to revisit:** when compositions of standard modules are built and named (`backlog:curated-compositions-of-standard-modules`).

## Options Considered

### Retire the standards package for the standard module (chosen)

Keep `module` as the one term, remove `standards-package`, rename the concern, and record compositions as a backlog item.

**Advantages**

- One word for one thing: every rule about what a repository selects names the standard module, which tools, manifests and checks already use.
- Nothing built changes meaning; only words in living documents and one vocabulary value move.
- The composition need is kept with a defined target and a trigger, not lost.

**Disadvantages**

- Each repository using the concern value migrates it at its next pin move.
- Sealed Changes keep the old word in the titles they copied, and another repository citing an old slug must change it at its pin move.

### Keep both terms and define the difference

Keep `standards-package` for a group's composition of standard modules.

**Advantages**

- No rename, and the composition has a word already.

**Disadvantages**

- The word names nothing built, so its rules cannot be checked, and readers keep mixing it with the standard module.
- It fixes a name before the composition's shape is known, which the naming pass at build time is meant to settle.

## Consequences

- `registry:terms` loses `standards-package`, and its `module` row no longer speaks of combining modules into a package; `registry:concerns` names `standard-modules`; `guideline:repository-routing` § Selecting, Combining and Overriding Standards speaks of standard modules; the kernel's `CLAUDE.md` and backlog items follow.
- No code, template, scaffold file or configuration key named the standards package, so no key migrates; the concern value migrates by `concerns-name-standard-modules`.
- Sealed Decisions say "standard module" in their text and titles, renamed in place under the foundation-work allowance; this Decision revises the two that ruled on packages. Two take new slugs, with every citation in the kernel rewritten; the titles sealed Changes copied keep the old word.
- Another repository moving its kernel pin runs `engine-migrate`, which renames the concern in its documents, and changes its own prose by hand.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
