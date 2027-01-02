---
decision_uuid: 6410e4fe-75a8-4dd3-8e4a-ffab63839199
decision_slug: 2026-12-09-facets-make-standard-modules-composable
title: "Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-09
concerns: [standard-modules, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T13:13:18Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, document_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
  - {document_kind: decision, document_uuid: a68225cc-043a-44a1-85d4-71ed582a1a7d, document_title: "Types cross between engines' standards through two manifest fields and one rule of the selection check, never a hand-written dependency"}
---

# Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force

## Challenge Statement

Standard modules are meant to be selected and combined, but their text silently assumed its context. The first modules written for the standards repository show it: an HTTP API module assumed JSON bodies, API Gateway and Lambda; an events module assumed DynamoDB as the consumer's store and EventBridge as the transport; and "never store a serialized JSON string in a persisted field" was one rule that several modules each needed. Across those three modules, seven `## When …` sections carried four such conditions, each inside a guideline or pattern, each adding statements. A project on Postgres that selected the events module was handed the DynamoDB rules, and a project that wanted the shared rule had to select the module of a datastore it did not use. A module must hold a core that stands alone and say precisely how it behaves when particular conditions are in force, without every session being handed every condition's text.

The same modules exposed a second confusion: the `technology` domain's sub-classification was called a stack, while "a stack" in ordinary use (aws-serverless) names a combination of products and facets, not the one product a standard is about. The kernel already promised "a conditional part keyed to a standard module" as a meaning of `requires`, with no mechanism behind it.

## Decision

1. **Ecosystem, not stack.** The `technology` domain's sub-classification is the **ecosystem**: the body of products and conventions a module's core governs (`aws`, `python`, `react`). It classifies a module (placement, finding, slot counting) and is never in force; a module sits under its ecosystem when it has exactly one, else `general/`, judged by its core alone. A named stack is a bundle: the modules and the facet instances selected with them.
2. **Facets: types and instances.** A facet is one selectable face of the work a standard is applied to; the facets selected together build up the whole. Where precision matters, a **facet type** is the axis (`payload-format`, `datastore`, `paging-style`) and a **facet instance** is a value of it that is selected (`payload-format-json`, `datastore-dynamodb`). Each item the work holds has one instance of a type (one payload format per API), yet a project may have several instances of one type in force, each binding only the items that pass its membership test; nothing makes the instances of a type exclusive. Generally both are called facets, and documents say "facet type" or "facet instance" where the difference matters.
3. **The facet registry.** Facets are defined in a `registries/facets.md`, held by a module that asserts no facet instance or by the selecting repository: each facet type is a level-2 heading with its definition, followed by a table of its instances (`| Facet instance | Definition | Membership test |`), each slug `{facet_type_slug}-{value}`. A facet type and a facet instance are each defined once among everything in force and never renamed or reused. There is no facet document kind.
4. **Three manifest keys.** `asserts_facet_instances` (selecting the module puts them in force), `requires_facet_instances` (the lock refuses unless they are in force) and `conditional_parts` (the facet instances the module has conditional parts for, each `{facet_instance_slug}` with, optionally, `cites_modules`). A module that names a facet instance requires the module whose registry defines it.
5. **Conditional parts.** A conditional part is text of one document of its module, applied only while its facet instance is in force, at `conditional-parts/{facet_instance_slug}/{record path}`. Parts only add statements, keep the module's statement identifiers, and are appended to their document when it is read. The core cites only core statements. This is the one mechanism behind "conditional part": `requires` keeps one meaning, that a module cites another's statements or documents or names a facet instance its registry defines. Alternative ways a module handles something (cursor or offset paging) are instances of one facet type, each with its own parts.
6. **Shared rules use the existing mechanism.** A rule several standards share is stated once, in the module that governs it, and cited and required by the others; or it is held in a conditional part keyed to the narrower facet instance, naming the other in words. Rules that apply where two or more facet instances meet have no mechanism of their own (deferred, below).
7. **Selection, bundle and lock.** Selections and bundles list `facet_instances`, each `{facet_instance_slug}`. The instances in force are those selected at the root and in the project, and those asserted by the modules in force. The lock records each instance in force with its facet type and where it came from; it does not record applied parts, which follow from the instances and the pinned manifests. The cache keeps each module whole; what a session is handed is filtered when it is read.
8. **Engine-held documents** take conditional parts the same way, in a `conditional-parts/` tree at their repository's root, applied by the facet instances of the lock in force there.

The shapes, keys and refusals: `artifact-types/registry.md` § Standard Module Manifest, § Facets and Conditional Parts, § Bundles, § Standard Module Selection and Lock; how to write and use them: `guideline:standard-modules` § Facets.

## Rationale

The perspective that decided it is that a standard should be selectable on its own merits: selecting one standard must never smuggle in another's conditions, and the text a session is handed should be exactly what binds the work in front of it. Everything else follows from putting the facet, not the module, at the centre. A facet instance names a face of the work once; a module says what it adds under it; the selection says which instances hold. The kernel's existing pieces already had this shape: a facet instance row is a slot row (a slug, a definition, a membership test), the provenance recorded in the lock mirrors `required_by` and `from_bundle`, and "keys a conditional part" was already a promised meaning of `requires`. So the design reuses the slot registry instead of inventing a document kind, and gives the promised conditional part its one mechanism instead of adding a second.

Two refinements came from a critique of the first proposal. If a facet were defined inside the module that asserts it, any module with a conditional part for the facet would have to require that module, and the closed lock would bring it, and its assertion, into force for everyone: the events module's DynamoDB part would then bind a Postgres project. Defining facets in a module that asserts nothing breaks that chain, and `cites_modules` lets a part cite the asserting module only while its facet instance is in force. And a part kept as its own file per document, in a tree named by its facet instance, leaves nothing per file in the manifest to drift, is never mistaken for a malformed document, and is appended to its document exactly where the old `## When …` section stood.

The axis returns as the **facet type**, and the selected value is the **facet instance**: the critique's point that "facet" named the value where libraries name the axis is resolved by naming both. The axis carries no exclusivity, since a project can legitimately hold a JSON API and protobuf events at once, or page one list by cursor and another by offset; each instance binds only its own items. "Facet" is kept, and "condition" was rejected, because the selected instances work together to build up the whole: a facet is a face of the work, not a constraint on it.

Handling variants, alternative parts a module offered for one facet with one chosen per selection, are dropped. No example needs them, and a facet type with several instances covers the needs seen so far: paging styles become instances of a `paging-style` facet type, each with its own parts, and a project selects the ones it uses. Keeping them would have added a second axis of choice to manifests, selections and the lock for no current module. Shared-rule facets are dropped for the same reason: a rule several standards need, such as the rule against serialized JSON in a persisted field, is stated once in the module that governs it and cited and required by the others, which the kernel already supports; where it binds only under one facet instance, it is held in that instance's part and names the other in words.

Replacing core statements was proposed and is deferred: no current module needs it, a replacing statement needs a new identifier so citers of the old one would cite something out of force, and a core statement that must change under a condition was never core.

**When to revisit:** the first core statement that cannot be split into per-instance parts (replacing); the first pair of facet instances that cannot both occur in one project (exclusivity); the second time a selector must add a part's cited module by hand (automatic closure); the first retired facet type or instance; the first facet instance whose modules must offer alternative parts, exactly one chosen per selection, where the alternatives cannot be separate facet instances (handling variants); the first shared rule that cannot be stated cleanly with a citation, `requires` and a part keyed to one facet instance (an integration-point mechanism: rules that apply where two or more facet instances meet); the first release that moves a statement between core and a part (the lock's report of such moves); the second `guardrail:standard-form` finding of a core that assumes a facet instance (telltale-word notices); the first guardrail or Conformance Question that is wrong for a project without the facet instance (facet-conditional guardrails and Conformance Questions).

## Options Considered

### Facet types and instances as registry entries, flat manifest keys, add-only conditional parts in a per-instance tree (chosen)

**Advantages**

- One mechanism: conditional parts keyed to facet instances, with "this module is in force" expressed by the module asserting a facet instance.
- A facet instance row has the slot row's shape, so no new document kind, template or citation prefix is needed, and a selecting repository can define its own facets where it defines its own slots.
- Requiring a facet's definer brings no facet instance into force, so selecting one module never imposes another's conditions.
- Naming the axis (facet type) lets the registry group an axis's instances and the lock say which axis each belongs to, without making them exclusive.
- The tree names the facet instance and the document, so the manifest lists only instances and nothing per file can drift; lint checks the tree against the documents.
- The cache and its digests are unchanged; filtering is a pure function of the instances in force and the manifests.

**Disadvantages**

- Text a module's documents held as one file is split across the document and its conditional parts; a reader of the repository sees the core without its parts unless they read through the tools.
- A part that needs a module asserting its facet instance must name it in `cites_modules`, and the selector adds that module by hand until closure is automatic.
- A rule that applies only where two facet instances meet sits in the narrower one's part, naming the other in words, until an integration-point mechanism exists.
- Every key is new, so a repository pinning an older kernel refuses a manifest, bundle, selection or lock that uses facets.

**The critique's points (consideration step `critique`, 2026-12-09), as ruled**

- Adopted:
  - a facet's definer asserts nothing, so supporting a facet never puts it in force (1);
  - facets are entries of `registries/facets.md`, as slots are, with no document kind (2);
  - one mechanism, the conditional part keyed to a facet instance (3);
  - flat keys `asserts_facet_instances`, `requires_facet_instances` and `conditional_parts`, never reusing `variant_slug` or a bare `requires` (4, 15, 16);
  - no handling variants: alternatives are instances of one facet type (5);
  - the axis returns as the facet type, with no exclusivity: several instances of one type may be in force, each binding only its own items (6);
  - shared rules use the existing mechanism, a statement cited and required or a part keyed to the narrower facet instance, until the integration-point trigger (7);
  - an ecosystem is distinct from a facet, and the ecosystem membership test reads the core alone (8, 9, 10);
  - a stack is a bundle that may list facet instances (12);
  - the inversion: the axis is the facet type and the selection the facet instance, with "facet" kept for both (13);
  - "conditional part", never a bare "part" (14);
  - a part is a section of one document at `conditional-parts/{facet_instance_slug}/{record path}`, with no front matter (17);
  - the cache stays whole and is filtered at read time (18);
  - a citation into a part not applied is refused at lock time (19);
  - a part names the modules it cites in `cites_modules`, checked in force (20);
  - definers assert nothing, so no asserts chain arises (21);
  - an engine's own documents take the same tree with no second declaration (22);
  - parts only add, and `replaces` is deferred (23);
  - identifiers survive a move between core and part (24);
  - a facet type or instance is never renamed or reused (25);
  - the lock records facet instance provenance, not each module's parts;
  - the placement test (31);
  - "a core stands alone" as a guideline rule, with a `guardrail:standard-form` checklist item (30);
  - the split between what tools enforce and what review judges (29).
- Deferred with triggers: conjunctions of facet instances, as an integration-point mechanism (26), facet-conditional Conformance Questions and guardrails (27), facet retirement tooling (25), and the lock's report of statements moving between core and parts (24).
- Declined: the minimal scope for one evening (32), because the maintainer ruled the full build, bundle `facet_instances` included.
- Noted: the rename is mostly data (11); new keys refuse older kernel pins, and the lock gains a migration step (28).

### A facet document kind, defined in the module that owns the facet, with a nested `facets:` manifest block (the first proposal)

**Advantages**

- Each facet's definition is a document with its own file, history and citation prefix (`facet:{slug}`).
- Definitions not in force could be withheld from a session.

**Disadvantages**

- A module supporting a facet would require its defining module, which asserts it, so the closed lock would put every supported facet in force for everyone.
- A kind, template, citation prefix and two lint checks to save one table row per facet.
- The nested block's `requires` and `variants` would collide with the manifest's `requires` and with `variant_slug`, which names an ecosystem value.

### Handling variants: alternative parts for one facet, one chosen per selection

**Advantages**

- A module could offer alternatives for one facet without a facet type to hold them.

**Disadvantages**

- A second axis of choice in manifests, selections, bundles and the lock, with defaults and a refusal for an unoffered choice, for no current example.
- What it offers is covered by a facet type with several instances, which a project may select together.

### Exclusive facet types (dimensions)

**Advantages**

- The lock could refuse two values of one axis in force at once.

**Disadvantages**

- Refuses real projects that hold two values of one axis on different items (a JSON API beside protobuf events).

### Shared-rule facets and integration points

**Advantages**

- A rule needed by several modules could be switched on once per project, or bind exactly where two facet instances meet.

**Disadvantages**

- The existing mechanism (a statement cited and required, or a part keyed to the narrower instance) states every shared rule seen so far; a dedicated mechanism waits for one it cannot.

### Parts keyed to modules as well as to facets

**Advantages**

- A part could depend directly on another module being selected.

**Disadvantages**

- Two mechanisms answer "is this part applied?", and a module's presence is already expressible by it asserting a facet instance.

### Parts that replace core statements

**Advantages**

- A module could change a core statement under a condition instead of splitting it.

**Disadvantages**

- The replacing statement needs a new identifier, so citers of the old one cite something out of force; two parts in force may replace one statement; and no current module needs it.

## Consequences

- The kernel renames the sub-classification in its documentation and fixtures; `engine-migrate` renames `stack` to `ecosystem` in a manifest's classifications. The standards repository renames its registry and manifests, and its ecosystem membership tests read the module's core.
- `module.yaml`, `bundle.yaml`, `selected-modules.yaml` and `selected-modules.lock` gain the keys above; `engine-migrate` adds `facet_instances: []` to an older lock. A repository pinning an older kernel refuses them, so the first module using facets names the kernel commit it needs.
- Lint, where modules are written: `FACET_REGISTRY` (facet types, their instances and rows), `FACET_MANIFEST` (instances resolve, a definer asserts nothing, the tree and the manifest agree, parts mirror documents), and `STATEMENT_CITATION` extended so a core cites only core and a part only core, its facet instance's parts and its cited modules; where a repository holds conditional parts of its own documents, `FACET_MANIFEST` checks them too.
- `engine-module lock` computes the facet instances in force, records each with its facet type and provenance, and refuses an undefined instance, a facet type defined twice, an unmet `requires_facet_instances`, a missing cited module, and a citation from applied text to text not applied; an instance in force that nothing has a part for is a notice.
- The loader and `engine-context-retrieval` hand a session a document's core with its applied parts only.
- Deferred, each with its trigger above: replacing statements, exclusive facet types, automatic closure over `cites_modules`, handling variants, an integration-point mechanism for rules where facet instances meet, facet retirement in the tools, a lock report of statements that became conditional, telltale-word notices for cores that assume a facet instance, and facet-conditional guardrails.
- Every pre-existing module and engine-held document is reviewed for facets (`backlog:review-standards-for-facets`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
