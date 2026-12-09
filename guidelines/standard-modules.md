---
guideline_uuid: 95e347b3-c817-430a-8a9a-51bbfd0c1970
guideline_slug: standard-modules
title: "Standard modules"
record_schema_version: 1
standing: active
related_records:
  - {record_kind: decision, record_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, record_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
  - {record_kind: decision, record_uuid: a68225cc-043a-44a1-85d4-71ed582a1a7d, record_title: "Types cross between engines' standards through two manifest fields and one rule of the selection check, never a hand-written dependency"}
  - {record_kind: decision, record_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, record_title: "Principles are records defined once, Decisions name the principles that ground them, and tensions are declared between two"}
  - {record_kind: decision, record_uuid: 6410e4fe-75a8-4dd3-8e4a-ffab63839199, record_title: "Facets make standard modules composable: a module's core stands alone and its conditional parts apply only while their facet is in force"}
---

# Standard modules

How a standard module (a released, versioned set of standards an engine or workspace selects) is written, released, required and cited, and how standards of different engines meet in one lock. A session reads it before it writes or changes a standard module, a release or a selection. The fields, commands and failures are in `artifact-types/registry.md` § Standard Module Manifest, § Slots, § Types Across Engines, § Facets and Conditional Parts and § Standard Module Selection and Lock; this guideline says how to use them. The tool is `engine-module` (also installed as `engine-standard-module`; `task module`, or `task standard-module`).

## Releases

- A standard module's version lives only in its release tag, `{module_slug}-{MAJOR.MINOR.PATCH}`; no file carries it. A selection pins a standard module by that tag or by a full commit (`MODULE_MANIFEST`, and `engine-module` refuses any other `rev`, another standard module's tag included).
- When a pin moves, `engine-module lock` lists each statement whose text changed, appeared or went. Treat every listed statement as altered unless the publisher's release says it is a correction; re-check what cites it.

## Statements and Citations

- Every statement of a shared standard starts with its permanent identifier, `` `{module_slug}#{words}` ``, at the start of its line or list item. The words are never renamed or reused. A statement whose meaning moves past its identifier is retired: its identifier goes into the manifest's `retired_statements` and a new statement is added.
- Another standard module's statement is cited only by its identifier, in backticks; never by line, heading or quotation.
- A part cites only its own standard module or a standard module its standard module requires directly, so the standard module that cites names the one it cites under `requires` (`STATEMENT_CITATION`, where the standard module is written).
- When the lock is written, every cited identifier must resolve inside it and must not be retired; the refusal names the citing standard module, the identifier and both states.

## Requirements

- `requires` has one meaning: this standard module cites statements or records of that one, or names a facet that one's facet registry defines. Name a standard module there for no other reason. A conditional part that cites a standard module asserting its facet names it in its entry's `cites_modules`, never in `requires`, which would put the facet in force for everyone (§ Facets).
- Never select by hand what a selected standard module requires: `engine-module lock` and `add` bring it in, at the release a selection or bundle pins, else at its newest release, and the lock says which standard module required it. Select it yourself only to pin it differently.
- No standard module requires itself, directly or through others (`MODULE_REQUIRES` where standard modules are written; `engine-module lock` everywhere).
- Depth is not capped. Lint reports each standard module's depth and closure size as a notice (`MODULE_DEPTH`); a standard module whose closure hands a session more than it needs is split or trimmed by its publisher.

## Classification and Placement

- A standard module's `classifications` name its domains (lines of work, never the form of what is produced) and, keyed by the name the publisher's `registries/domains.md` gives it, its values of each domain's sub-classification (an ecosystem, for `technology`: the body of products and conventions the standard governs, such as `aws`, `python` or `react`). A standard that holds in every line of work carries no domain.
- Classify by the core alone. A standard module whose conditional parts concern a product is not of that product's ecosystem; only what its core states counts.
- An ecosystem classifies a standard module; a facet is a condition of the work. Never key a conditional part to an ecosystem, and never record the same fact as both: a named stack (aws-serverless) is a bundle of standard modules and the facets selected with them, not a classification.
- In a publishing repository that sets `module_placement_root`, a standard module sits at `result-kind/` when it defines a result kind; else under one of its domains, then its one variant or `general/`; else under `general/`. A directory past 100 entries splits by single letters, one at a time (`MODULE_CLASSIFICATION`).
- A slot that takes `one-per-variant` holds one general standard module and one per variant; a standard module with several variants counts for each.

## Types Across Engines

- A standard module that defines a type value lists it under `provides_types` with the engines that must act on it. Which engines act on a type is stated there, once; adding an engine edits that standard module and no other.
- A standard module that says how to build a value lists it under `fulfils_types` for one engine, with `variant_slug` only where fulfilments for different variants differ. If it cites the type's definition, it requires the providing standard module.
- Never write a dependency between engines' standards by hand. The lock check pairs them: for every provided value and every engine working there that acts on it, exactly one standard module in force fulfils it, one per variant where fulfilments name one; a value has one provider; a fulfilment with no provider is a notice.
- A design uses only values its lock provides. Run `engine-module types --uses …` (or the engine's own check, which calls the same function) whenever a design changes, as well as when the lock does: a new value in a design can make a valid lock insufficient.

## What a Selecting Repository May Change

- Never supersede, revise or retire a record inside a standard module you select (`RELATION_TARGET`). Disagree by an override record of your own.

## Principles

- A principle is a `principle` record, written once: in a principles standard module when a selectable standard rests on it, in an engine's repository when only that engine's conduct does; never in a standard's own standard module. A principles standard module requires nothing but a broader principles standard module, and a standard that cites a principle requires its principles standard module directly. Two standard modules defining one principle slug cannot be locked together.
- Each standard's parts and each Decision name the principles they realize under `principles`; a sentence that restates a principle is replaced by the reference (`guideline:writing-records` § Principles).

## Facets

A facet is one selectable face of the work a standard is applied to: a condition in force (a payload format, a datastore, a host, a front door) or a shared rule switched on (no serialized JSON string in a persisted field). The shapes and refusals are in `artifact-types/registry.md` § Facets and Conditional Parts; the worked reasons in `decision:2026-12-09-facets-make-standard-modules-composable`.

- **The core stands alone.** A standard module's core assumes no facet: every statement in it holds whatever condition the work is in. A statement that holds only under a condition goes in a conditional part for that condition's facet, keeping its scoping words ("where the consumer's store is DynamoDB"), since a facet in force means the condition occurs somewhere at the root or in the project, not that it holds for every item. A core example may be given in one named format when it says so ("In JSON:"); an example that only makes sense under a facet moves to that facet's part.
- **Define a facet once**, as a row of `registries/facets.md`: a slug of the form `{aspect}-{value}` (`payload-format-json`, `datastore-dynamodb`, `handler-host-aws-lambda`), a definition, and a membership test a reader can answer of one item. Hold the registry in a standard module that asserts no facet, or in the selecting repository; a standard module that names a facet requires the one that defines it, which then brings no facet with it. Never rename or reuse a facet slug; a facet whose meaning moves is a new facet.
- **Assert a facet** (`asserts_facets`) only when selecting the standard module means the condition occurs: a standard module about DynamoDB item design asserts `datastore-dynamodb`. Require a facet (`requires_facets`) only when the core truly cannot apply without it; prefer a conditional part.
- **Write a conditional part** for each record a facet changes, at `conditional-parts/{facet_slug}/{record path}`: the text of the old `## When …` section, with its heading, its statements and their identifiers unchanged. Parts only add statements; a core statement that must differ under a condition was never core, so split it into a part for each condition. A part is keyed to one facet; text that needs two goes in the part of the narrower one and names the other in words.
- **Place a statement by this test:** would it still bind if this standard module were not selected and the facet were in force? Then it belongs to the standard module that governs the facet's product, under its ecosystem, not in a part here.
- **Cite across the boundary only one way.** The core cites core statements. A part cites the core, other parts for its facet, and the standard modules its entry names in `cites_modules`; those must be in force with the facet, and the selector adds them until the lock brings them in itself.
- **Offer handling variants** when the standard module has more than one sound way to handle a facet (an API behind API Gateway's REST or HTTP flavour): list them on the facet's entry with exactly one default, and put each one's text under `conditional-parts/{facet_slug}/handling-variants/{handling_variant_slug}/`. A selection chooses one per facet, so name handling variants alike across standard modules that handle one facet.
- **Moving a statement between the core and a part** changes when it binds though its text does not: treat it as an altered statement in the release, as `engine-module lock` does not report it yet.
- **Select facets** in a selection or bundle (`facets`), with a `handling_variant_slug` where a choice is wanted. A named stack is published as a bundle of its standard modules and facets. A facet in force that no standard module has a part for is reported as a notice, not refused.
