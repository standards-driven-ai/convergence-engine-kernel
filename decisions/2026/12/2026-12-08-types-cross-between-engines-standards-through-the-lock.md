---
decision_uuid: a68225cc-043a-44a1-85d4-71ed582a1a7d
decision_slug: 2026-12-08-types-cross-between-engines-standards-through-the-lock
title: "Types cross between engines' standards through two manifest fields and one rule of the selection check, never a hand-written dependency"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [standard-modules, repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
cites_decisions:
  - {document_kind: decision, document_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, document_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
---

# Types cross between engines' standards through two manifest fields and one rule of the selection check, never a hand-written dependency

## Challenge Statement

Engines share values across their standards. A design engine's standard defines a type (a form, a batch read, a cache over a port) that a design may use; the implementation engine's standards must say how to build it, and only for the stacks they cover. If nothing ties the two together, a project can select a design standard whose types no selected implementation standard fulfils, or two that fulfil one type for one engine differently, and nobody learns of it until code is written. Writing a dependency by hand from each engine's standard to the other's would tie publishers together and multiply as engines are added: each new engine would mean editing every standard module that provides a type it acts on. Trials on synthetic catalogs (2026-12-03) found that hand-written requirements missed most planted faults, while declared provision and fulfilment found every one and reported none falsely; those counts are true by construction of the trial's own checker, so the first real catalog is still owed.

## Decision

Adopted as a proposal: the rule below is built and runs, and it is ratified as a rule only after it has run once on the first real catalog of type values and its counts are confirmed there.

1. **Two manifest fields.** `provides_types` lists the type values a standard module defines, each with `acting_engine_slugs`, the engines that must act on it; which engines act on a type is stated once, on the standard module that declares it, so adding an engine edits that standard module and no provider. `fulfils_types` lists the values a standard module says how to build, each for one engine (`engine_slug`) and, where two could differ, for one value of the standard module's own sub-classification (`variant_slug`, a stack).
2. **One more rule in the selection check.** For every type value the standard modules in force provide, and every engine working there (the selection's `engines`) that must act on it, exactly one standard module in force fulfils it, one per variant where fulfilments name one. A type has one provider. A fulfilment of a value nothing in force provides is a notice, never a failure.
3. **A design may use only values its lock provides.** `engine-module types --uses …` reports the values in force, who provides and fulfils each, and fails naming any used value nothing provides; an engine's check runs the same function on each design.
4. **When it runs.** When the lock is written and loaded, as part of the one pass over the closed lock, and whenever a design changes, because a new value in a design can make a valid lock insufficient.
5. **No hand-written dependency and no new kind of file.** The rule has the shape of one-per-slot and required slots, with a type value as the slot. A standard module that cites the type definition it fulfils requires the providing standard module because of the citation, under the one meaning `requires` has. Whether one standard module or two holds the two sides is the publisher's choice.

The fields and the rule: `artifact-types/registry.md` § Standard Module Manifest, § Types Across Engines; how to use them: `guideline:standard-modules` § Types Across Engines.

## Rationale

The aim is that quality is never given up to avoid dependencies between engines' standards, and that where they are needed they are supported efficiently and at scale. One selection per project already lists every engine working there and gives them one lock, so the lock is the one place where both sides of every crossing value are visible together. Checking there needs nothing written between engines' standards: each standard module states only its own side, and the check pairs them. That is what makes it scale: an engine added to a project adds a check, not edits to other publishers' standard modules.

Putting the list of acting engines on the providing standard module, rather than on each fulfilment or in the selection, follows from who changes it: the author of a type decides which engines must act on it. Counting fulfilments per engine and variant, rather than per type alone, follows from the type bank's own shape, where one type is built differently per stack. A fulfilment with nothing providing it is harmless for the project, often a standard module ahead of its provider, so it is reported and never stops work. The check is the same kind of one-pass rule as slots, so it runs in under 5 ms at 500 pins in the trial and adds nothing measurable to a lock.

The closest prior art is Terraform, where each standard module declares the providers it needs, one command checks the whole tree and a lock records the result (developer.hashicorp.com, read 2026-12-03).

**When to revisit:** the first real catalog of type values, on which the rule is run once to confirm the trial's counts; a type that must be fulfilled differently on some axis other than a variant; a project whose engines are not all listed in its selection.

## Options Considered

### Declared provision and fulfilment, checked in the lock (chosen)

**Advantages**

- Every planted fault was found and none reported falsely in the trial, where hand-written requirements missed most.
- Nothing is written between publishers; each standard module states its own side.
- Adding an engine edits one place, the standard module that declares the type.
- It reuses the selection check's one pass and shape, so no new mechanism or file is needed.

**Disadvantages**

- The trial's counts are true by construction; the rule has not met a real catalog.
- A project whose selection omits an engine working there is not checked for that engine.

### Hand-written requirements between engines' standards

**Advantages**

- Uses `requires`, which already exists.

**Disadvantages**

- Most planted faults were missed: a requirement says a standard module is present, not that each value is fulfilled for each engine.
- Every new engine means editing every standard module that provides a value it acts on, across publishers.
- It gives `requires` a second meaning beside citation.

### A shared type registry per project, written by hand

**Advantages**

- One readable list of the values a project uses.

**Disadvantages**

- A generated list kept by hand drifts from the standard modules it summarizes.
- It duplicates what the manifests already say.

## Consequences

- The manifest carries `provides_types` and `fulfils_types`; `engine-module lock` and loading check the rule and print its notices; `engine-module types` reports and checks a design's uses.
- An engine that produces designs runs the check on each changed design through its own check provider.
- The first real catalog is the trial owed before relying on the counts; until it has run, this Decision stands as a proposal, and a finding of the rule is reviewed as a proposal's would be.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
