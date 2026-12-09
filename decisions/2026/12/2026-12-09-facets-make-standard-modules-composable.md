---
decision_uuid: 6410e4fe-75a8-4dd3-8e4a-ffab63839199
decision_slug: 2026-12-09-facets-make-standard-modules-composable
title: "Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [standards-packages, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T09:00:00Z"}
related_records:
  - {record_kind: decision, record_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, record_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
  - {record_kind: decision, record_uuid: a68225cc-043a-44a1-85d4-71ed582a1a7d, record_title: "Types cross between engines' standards through two manifest fields and one rule of the selection check, never a hand-written dependency"}
---

# Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force

## Challenge Statement

Standard modules are meant to be selected and combined, but their text silently assumed its context. The first modules written for the standards repository show it: an HTTP API module assumed JSON bodies, API Gateway and Lambda; an events module assumed DynamoDB as the consumer's store and EventBridge as the transport; and "never store a serialized JSON string in a persisted field" was one rule that several modules each needed. Across those three modules, seven `## When …` sections carried four such conditions, each inside a guideline or pattern, each adding statements. A project on Postgres that selected the events module was handed the DynamoDB rules, and a project that wanted the shared rule had to select the module of a datastore it did not use. A module must hold a core that stands alone and say precisely how it behaves when particular conditions are in force, without every session being handed every condition's text.

The same modules exposed a second confusion: the `technology` domain's sub-classification was called a stack, while "a stack" in ordinary use (aws-serverless) names a combination of products and conditions, not the one product a standard is about. The kernel already promised "a conditional part keyed to a standard module" as a meaning of `requires`, with no mechanism behind it.

## Decision

1. **Ecosystem, not stack.** The `technology` domain's sub-classification is the **ecosystem**: the body of products and conventions a module's core governs (`aws`, `python`, `react`). It classifies a module (placement, finding, slot counting) and is never in force; a module sits under its ecosystem when it has exactly one, else `general/`, judged by its core alone. A named stack is a bundle: the modules and the facets selected with them.
2. **Facets.** A facet is one selectable face of the work a standard is applied to: a condition in force (a payload format, a datastore, a host, a front door) or a shared rule switched on. A facet in force means the condition occurs in the root or the project; each conditional statement binds only the items that pass the facet's membership test. A facet is a row of a `registries/facets.md` (facet, definition, membership test), held by a module that asserts no facet or by the selecting repository, defined once among everything in force, and never renamed or reused. There is no facet record kind.
3. **Three manifest keys.** `asserts_facets` (selecting the module puts them in force), `requires_facets` (the lock refuses unless they are in force) and `conditional_parts` (the facets the module has conditional parts for, each optionally with `cites_modules` and `handling_variants`). A module that names a facet requires the module whose registry defines it.
4. **Conditional parts.** A conditional part is text of one record of its module, applied only while its facet is in force, at `conditional-parts/{facet_slug}/{record path}`; a handling variant's at `conditional-parts/{facet_slug}/handling-variants/{handling_variant_slug}/{record path}`. Parts only add statements, keep the module's statement identifiers, and are appended to their record when it is read. The core cites only core statements. This is the one mechanism behind "conditional part": `requires` keeps one meaning, that a module cites another's statements or records or names a facet its registry defines.
5. **Handling variants.** A module may offer alternative ways of handling one facet, one marked default; a selection chooses one per facet, else each module's default applies.
6. **Selection, bundle and lock.** Selections and bundles list `facets`, each optionally with its `handling_variant_slug`. Facets in force are those selected at the root and in the project, and those asserted by the modules in force. The lock records each facet in force with where it came from; it does not record applied parts, which follow from the facets and the pinned manifests. The cache keeps each module whole; what a session is handed is filtered when it is read.
7. **Engine-held records** take conditional parts the same way, in a `conditional-parts/` tree at their repository's root, applied by the facets of the lock in force there.

The shapes, keys and refusals: `artifact-types/registry.md` § Standard Module Manifest, § Facets and Conditional Parts, § Bundles, § Standard Module Selection and Lock; how to write and use them: `guideline:standard-modules` § Facets.

## Rationale

The perspective that decided it is that a standard should be selectable on its own merits: selecting one standard must never smuggle in another's conditions, and the text a session is handed should be exactly what binds the work in front of it. Everything else follows from putting the condition, not the module, at the centre. A facet names the condition once; a module says what it adds under it; the selection says which conditions hold. The kernel's existing pieces already had this shape: a facet row is a slot row (a slug, a definition, a membership test), the provenance recorded in the lock mirrors `required_by` and `from_bundle`, and "keys a conditional part" was already a promised meaning of `requires`. So the design reuses the slot registry instead of inventing a record kind, and gives the promised conditional part its one mechanism instead of adding a second.

Two refinements came from a critique of the first proposal. If a facet were defined inside the module that asserts it, any module with a conditional part for the facet would have to require that module, and the closed lock would bring it, and its assertion, into force for everyone: the events module's DynamoDB part would then bind a Postgres project. Defining facets in a module that asserts nothing breaks that chain, and `cites_modules` lets a part cite the asserting module only while its facet is in force. And a part kept as its own file per record, in a tree named by its facet, leaves nothing per file in the manifest to drift, is never mistaken for a malformed record, and is appended to its record exactly where the old `## When …` section stood.

Handling variants are kept, against the critique's proposal to drop them, because the maintainer asked that a module may offer alternative ways of handling one facet (an API behind API Gateway's REST or HTTP flavour). The critique's alternative, narrower facets in an exclusive dimension, would make the module's own choice a condition of the work and need dimensions, which are deferred. Shared-rule facets are kept for the same reason: the maintainer's own example is the rule against serialized JSON in a persisted field, which several modules support and a project switches on once. "Facet" is kept as the term; it names the value, not the axis, which the critique noted inverts library usage, and that inversion is accepted because no axis ("dimension") is introduced.

Replacing core statements was proposed and is deferred: no current module needs it, a replacing statement needs a new identifier so citers of the old one would cite something out of force, and a core statement that must change under a condition was never core. Exclusive facets are deferred because a project can legitimately hold a JSON API and protobuf events at once, so exclusivity would refuse real projects.

**When to revisit:** the first core statement that cannot be split into per-condition parts (replacing); the first pair of facets that cannot both occur in one project (exclusivity); the second time a selector must add a part's cited module by hand (automatic closure); the first engine-held record that needs handling variants; the first retired facet.

## Options Considered

### Facets as registry rows, flat manifest keys, add-only conditional parts in a per-facet tree, handling variants kept (chosen)

**Advantages**

- One mechanism: conditional parts keyed to facets, with "this module is in force" expressed by the module asserting a facet.
- A facet row has the slot row's shape, so no new record kind, template or citation prefix is needed, and a selecting repository can define its own facets where it defines its own slots.
- Requiring a facet's definer brings no facet into force, so selecting one module never imposes another's conditions.
- The tree names the facet and the record, so the manifest lists only facets and nothing per file can drift; lint checks the tree against the records.
- The cache and its digests are unchanged; filtering is a pure function of the facets in force and the manifests.
- Handling variants let a module offer the alternatives the maintainer asked for without making them conditions of the work.

**Disadvantages**

- Text a module's records held as one file is split across the record and its conditional parts; a reader of the repository sees the core without its parts unless they read through the tools.
- A part that needs a module asserting its facet must name it in `cites_modules`, and the selector adds that module by hand until closure is automatic.
- Every key is new, so a repository pinning an older kernel refuses a manifest, bundle, selection or lock that uses facets.

**The critique's points (consideration step `critique`, 2026-12-09), as ruled**

- Adopted:
  - a facet's definer asserts nothing, so supporting a facet never puts it in force (1);
  - facets are rows of `registries/facets.md`, as slots are, with no record kind (2);
  - one mechanism, the conditional part keyed to a facet (3);
  - flat keys `asserts_facets`, `requires_facets` and `conditional_parts`, never reusing `variant_slug` or a bare `requires` (4, 15, 16);
  - no `dimension` and no exclusivity, deferred with a trigger (6, 13);
  - an ecosystem is distinct from a facet, and the ecosystem membership test reads the core alone (8, 9, 10);
  - a stack is a bundle that may list facets (12);
  - "conditional part", never a bare "part" (14);
  - a part is a section of one record at `conditional-parts/{facet_slug}/{record path}`, with no front matter (17);
  - the cache stays whole and is filtered at read time (18);
  - a citation into a part not applied is refused at lock time (19);
  - a part names the modules it cites in `cites_modules`, checked in force (20);
  - definers assert nothing, so no asserts chain arises (21);
  - an engine's own records take the same tree with no second declaration (22);
  - parts only add, and `replaces` is deferred (23);
  - identifiers survive a move between core and part (24);
  - a facet is never renamed or reused (25);
  - the lock records facet provenance, not each module's parts;
  - the placement test (31);
  - "a core stands alone" as a guideline rule, with a `guardrail:standard-form` checklist item (30);
  - the split between what tools enforce and what review judges (29).
- Deferred with triggers: conjunctions (26), facet-conditional Conformance Questions and guardrails (27), facet retirement tooling (25), and the lock's report of statements moving between core and parts (24).
- Declined:
  - folding handling variants into exclusive dimensions (5, 6), because a module's choice of handling is not a condition of the work and the maintainer asked for the choice;
  - dropping shared-rule facets (7), because a shared rule switched on per project is a selectable face of the work as much as a condition is;
  - renaming `facet` (13);
  - the minimal scope for one evening (32), because the maintainer ruled the full build, handling variants and bundle `facets` included.
- Noted: the rename is mostly data (11); new keys refuse older kernel pins, and the lock gains a migration step (28).

### A facet record kind, defined in the module that owns the facet, with a nested `facets:` manifest block (the first proposal)

**Advantages**

- Each facet's definition is a record with its own file, history and citation prefix (`facet:{slug}`).
- Definitions not in force could be withheld from a session.

**Disadvantages**

- A module supporting a facet would require its defining module, which asserts it, so the closed lock would put every supported facet in force for everyone.
- A kind, template, citation prefix and two lint checks to save one table row per facet.
- The nested block's `requires` and `variants` would collide with the manifest's `requires` and with `variant_slug`, which names an ecosystem value.

### No handling variants: alternatives as narrower facets in an exclusive dimension (the critique's proposal)

**Advantages**

- One mechanism for "exactly one of these applies".

**Disadvantages**

- Makes a module's own choice of handling a condition of the work, which it is not.
- Needs exclusive dimensions, which would refuse real projects where two values occur together.
- Drops what the maintainer asked for.

### Parts keyed to modules as well as to facets

**Advantages**

- A part could depend directly on another module being selected.

**Disadvantages**

- Two mechanisms answer "is this part applied?", and a module's presence is already expressible by it asserting a facet.

### Parts that replace core statements

**Advantages**

- A module could change a core statement under a condition instead of splitting it.

**Disadvantages**

- The replacing statement needs a new identifier, so citers of the old one cite something out of force; two parts in force may replace one statement; and no current module needs it.

## Consequences

- The kernel renames the sub-classification in its documentation and fixtures; `engine-migrate` renames `stack` to `ecosystem` in a manifest's classifications. The standards repository renames its registry and manifests, and its ecosystem membership tests read the module's core.
- `module.yaml`, `bundle.yaml`, `selected-modules.yaml` and `selected-modules.lock` gain the keys above; `engine-migrate` adds `facets: []` to an older lock. A repository pinning an older kernel refuses them, so the first module using facets names the kernel commit it needs.
- Lint, where modules are written: `FACET_REGISTRY` (rows), `FACET_MANIFEST` (facets resolve, a definer asserts nothing, the tree and the manifest agree, parts mirror records), and `STATEMENT_CITATION` extended so a core cites only core and a part only core, its facet's parts and its cited modules; where a repository holds conditional parts of its own records, `FACET_MANIFEST` checks them too.
- `engine-module lock` computes the facets in force, records their provenance, and refuses an undefined or twice-defined facet, an unmet `requires_facets`, a missing cited module, an unknown handling variant, and a citation from applied text to text not applied; a facet in force that nothing has a part for is a notice.
- The loader and `engine-context-retrieval` hand a session a record's core with its applied parts only.
- Deferred, each with its trigger above: replacing statements, exclusive facets, automatic closure over `cites_modules`, handling variants for engine-held records, facet retirement in the tools, a lock report of statements that became conditional, telltale-word notices for cores that assume a facet, facet-conditional guardrails, and conjunctions of facets.
- Every pre-existing module and engine-held record is reviewed for facets (`backlog:review-standards-for-facets`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
