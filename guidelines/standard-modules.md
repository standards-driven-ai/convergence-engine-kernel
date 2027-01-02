---
guideline_uuid: 95e347b3-c817-430a-8a9a-51bbfd0c1970
guideline_slug: standard-modules
title: "Standard modules"
document_schema_version: 4
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, document_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
  - {document_kind: decision, document_uuid: a68225cc-043a-44a1-85d4-71ed582a1a7d, document_title: "Types cross between engines' standards through two manifest fields and one rule of the selection check, never a hand-written dependency"}
  - {document_kind: decision, document_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, document_title: "Principles are documents defined once, Decisions name the principles that ground them, and tensions are declared between two"}
  - {document_kind: decision, document_uuid: 2d29a78e-0d6f-4cf1-8f3e-201532cd4052, document_title: "A grant names a standard module's capability qualified by its slug"}
  - {document_kind: decision, document_uuid: 6410e4fe-75a8-4dd3-8e4a-ffab63839199, document_title: "Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force"}
  - {document_kind: decision, document_uuid: 7033e3df-7d60-47e5-a2f2-0cd969dfc5fe, document_title: "Principles and tensions stand alone in principles standard modules, and a tension's module requires the principles it names", backs_section: "Principles"}
  - {document_kind: decision, document_uuid: 89e87d36-d5e1-4329-bd53-6c181a8708fb, document_title: "Every governed file is a document, and a record is an account written at the time", backs_section: "Facets"}
  - {document_kind: decision, document_uuid: 89e87d36-d5e1-4329-bd53-6c181a8708fb, document_title: "Every governed file is a document, and a record is an account written at the time", backs_section: "Requirements"}
  - {document_kind: decision, document_uuid: 89e87d36-d5e1-4329-bd53-6c181a8708fb, document_title: "Every governed file is a document, and a record is an account written at the time", backs_section: "Signing a Standard Module's Kinds"}
  - {document_kind: decision, document_uuid: 89e87d36-d5e1-4329-bd53-6c181a8708fb, document_title: "Every governed file is a document, and a record is an account written at the time", backs_section: "What a Selecting Repository May Change"}
  - {document_kind: decision, document_uuid: 6777f180-6749-4e44-9290-3dd3dd83cfa1, document_title: "A release tag is the slug of what is released and its version, annotated and never moved", backs_section: "Releases"}
---

# Standard modules

How a standard module (a released, versioned set of standards an engine or workspace selects) is written, released, required and cited, and how standards of different engines meet in one lock. A session reads it before it writes or changes a standard module, a release or a selection. The fields, commands and failures are in `artifact-types/registry.md` § Standard Module Manifest, § Slots, § Types Across Engines, § Facets and Conditional Parts and § Standard Module Selection and Lock; this guideline says how to use them. The tool is `engine-module` (also installed as `engine-standard-module`; `task module`, or `task standard-module`).

## Releases

- A standard module's version lives only in its release tag, `{module_slug}-v{MAJOR.MINOR.PATCH}`; no file carries it. A selection pins a standard module by that tag or by a full commit (`MODULE_MANIFEST`, and `engine-module` refuses any other `rev`, another standard module's tag included).
- When a pin moves, `engine-module lock` lists each statement whose text changed, appeared or went. Treat every listed statement as altered unless the publisher's release says it is a correction; re-check what cites it.

## Statements and Citations

- Every statement of a shared standard starts with its permanent identifier, `` `{module_slug}#{words}` ``, at the start of its line or list item. The words are never renamed or reused. A statement whose meaning moves past its identifier is retired: its identifier goes into the manifest's `retired_statements` and a new statement is added.
- Another standard module's statement is cited only by its identifier, in backticks; never by line, heading or quotation.
- A part cites only its own standard module or a standard module its standard module requires directly, so the standard module that cites names the one it cites under `requires` (`STATEMENT_CITATION`, where the standard module is written).
- When the lock is written, every cited identifier must resolve inside it and must not be retired; the refusal names the citing standard module, the identifier and both states.

## Requirements

- `requires` has one meaning: this standard module cites statements or documents of that one, or names a facet instance that one's facet registry defines. Name a standard module there for no other reason. A conditional part that cites a standard module asserting its facet instance names it in its entry's `cites_modules`, never in `requires`, which would put the facet instance in force for everyone (§ Facets).
- Never select by hand what a selected standard module requires: `engine-module lock` and `add` bring it in, at the release a selection or bundle pins, else at its newest release, and the lock says which standard module required it. Select it yourself only to pin it differently.
- No standard module requires itself, directly or through others (`MODULE_REQUIRES` where standard modules are written; `engine-module lock` everywhere).
- Depth is not capped. Lint reports each standard module's depth and closure size as a notice (`MODULE_DEPTH`); a standard module whose closure hands a session more than it needs is split or trimmed by its publisher.

## Classification and Placement

- A standard module's `classifications` name its domains (lines of work, never the form of what is produced) and, keyed by the name the publisher's `registries/domains.md` gives it, its values of each domain's sub-classification (an ecosystem, for `technology`: the body of products and conventions the standard governs, such as `aws`, `python` or `react`). A standard that holds in every line of work carries no domain.
- Classify by the core alone. A standard module whose conditional parts concern a product is not of that product's ecosystem; only what its core states counts.
- An ecosystem classifies a standard module; a facet is a face of the work. Never key a conditional part to an ecosystem, and never record the same fact as both: a named stack (aws-serverless) is a bundle of standard modules and the facet instances selected with them, not a classification.
- In a publishing repository that sets `module_placement_root`, a standard module sits at `result-kind/` when it defines a result kind; else under one of its domains, then its one variant or `general/`; else under `general/`. A directory past 100 entries splits by single letters, one at a time (`MODULE_CLASSIFICATION`).
- A slot that takes `one-per-variant` holds one general standard module and one per variant; a standard module with several variants counts for each.

## Types Across Engines

- A standard module that defines a type value lists it under `provides_types` with the engines that must act on it. Which engines act on a type is stated there, once; adding an engine edits that standard module and no other.
- A standard module that says how to build a value lists it under `fulfils_types` for one engine, with `variant_slug` only where fulfilments for different variants differ. If it cites the type's definition, it requires the providing standard module.
- Never write a dependency between engines' standards by hand. The lock check pairs them: for every provided value and every engine working there that acts on it, exactly one standard module in force fulfils it, one per variant where fulfilments name one; a value has one provider; a fulfilment with no provider is a notice.
- A design uses only values its lock provides. Run `engine-module types --uses …` (or the engine's own check, which calls the same function) whenever a design changes, as well as when the lock does: a new value in a design can make a valid lock insufficient.

## Signing a Standard Module's Kinds

- A sealed kind a standard module declares names the capability that signs it in its `signed_by`, and that declaration registers it: the kernel's `registry:capabilities` does not list it.
- How a grant names it, bare where the module is selected and as `{module_slug}/{capability}` anywhere: `guideline:members-and-grants` § Grants.
- `engine-document ratify`, `sign-statement` and `engine-review gate` read the selected standard modules' kinds, so they need the selected modules synced (`engine-module sync`; `artifact-types/registry.md` § Standard Module Selection and Lock). Why: `decision:2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug`.

## What a Selecting Repository May Change

- Never supersede, revise or retire a document inside a standard module you select (`RELATION_TARGET`). Disagree by an override document of your own.

## Principles

- A principle is a `principle` document, written once: in a principles standard module when a selectable standard rests on it, in an engine's repository when only that engine's conduct does; never in a standard's own standard module. A principles standard module requires nothing but a broader principles standard module, and a standard that cites a principle requires its principles standard module directly. Two standard modules defining one principle slug cannot be locked together.
- A tension stands alone in the same way: write it in a principles standard module, or in an engine's repository when only that engine's conduct rests on it; never beside a standard. A principles standard module holds only principles, tensions and the Decisions that admit them (`PRINCIPLES_STAND_ALONE`), so no standard's release can take away a principle or tension that others rest on.
- A principles standard module holds one principle or one tension, beside the Decisions that admit it (`PRINCIPLES_STAND_ALONE`), so each is selected, required, released and retired on its own: a standard requires exactly the principles it rests on. Many such modules from one source cost no more to lock or sync than one, since `engine-module` asks each source for its tags once a run and fetches the commits and files it needs in batches (`artifact-types/registry.md` § Standard Module Selection and Lock).
- A tension's standard module defines, or requires directly, every principle the tension names; never a principle at the repository's home (`TENSION_REQUIRES`, where the module is written). So a lock that holds a tension holds both its principles.
- Each standard's parts and each Decision name the principles they realize under `principles`; a sentence that restates a principle is replaced by the reference (`guideline:writing-documents` § Principles).

## Facets

A facet is one selectable face of the work a standard is applied to (a payload format, a datastore, a host, a paging style); the facets selected together build up the whole. Where precision matters, say **facet type** for the axis (`payload-format`) and **facet instance** for a selected value of it (`payload-format-json`). The shapes and refusals are in `artifact-types/registry.md` § Facets and Conditional Parts; the worked reasons in `decision:2026-12-09-facets-make-standard-modules-composable`.

- **The core stands alone.** A standard module's core assumes no facet instance: every statement in it holds whatever the work is built on. A statement that holds only for one facet instance goes in a conditional part for it, keeping its scoping words ("where the consumer's store is DynamoDB"), since an instance in force means it occurs somewhere at the root or in the project, not that it holds for every item. A core example may be given in one named format when it says so ("In JSON:"); an example that only makes sense under a facet instance moves to that instance's part.
- **Define facets once**, in `registries/facets.md`, laid out as `artifact-types/registry.md` § Facets and Conditional Parts states, with a membership test a reader can answer of one item. Hold the registry in a standard module that asserts no facet instance, or in the selecting repository; a standard module that names a facet instance requires the one that defines it, which then brings none with it. Never rename or reuse a facet type or instance slug; one whose meaning moves is a new one.
- **Assert a facet instance** (`asserts_facet_instances`) only when selecting the standard module means it occurs: a standard module about DynamoDB item design asserts `datastore-dynamodb`. Require one (`requires_facet_instances`) only when the core truly cannot apply without it; prefer a conditional part.
- **Write a conditional part** for each document a facet instance changes, at `conditional-parts/{facet_instance_slug}/{record path}`: the text of the old `## When …` section, with its heading, its statements and their identifiers unchanged. Parts only add statements; a core statement that must differ by instance was never core, so split it into a part for each instance. When a standard module has more than one sound way to handle something (cursor or offset paging), make each way an instance of one facet type (`paging-style-cursor`, `paging-style-offset`), with a part for each.
- **A rule several standards share** is stated once, in the standard module that governs it, and cited and required by the others; or it goes in a conditional part keyed to the narrower facet instance, naming the other in words.
- **Place a statement by this test:** would it still bind if this standard module were not selected and the facet instance were in force? Then it belongs to the standard module that governs the instance's product, under its ecosystem, not in a part here.
- **Cite across the boundary only one way.** The core cites core statements. A part cites the core, other parts for its facet instance, and the standard modules its entry names in `cites_modules`; those must be in force with the instance, and the selector adds them until the lock brings them in itself.
- **Moving a statement between the core and a part** changes when it binds though its text does not: treat it as an altered statement in the release, as `engine-module lock` does not report it yet.
- **Select facet instances** in a selection or bundle (`facet_instances`, each `{facet_instance_slug}`). A named stack is published as a bundle of its standard modules and facet instances. A facet instance in force that no standard module has a part for is reported as a notice, not refused.
