---
guideline_uuid: 95e347b3-c817-430a-8a9a-51bbfd0c1970
guideline_slug: standard-modules
title: "Standard modules"
record_schema_version: 1
standing: draft
related_records:
  - {record_kind: decision, record_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, record_title: "Standard modules are declared by a manifest, pinned by a lock, and loaded from a cache"}
  - {record_kind: decision, record_uuid: a68225cc-043a-44a1-85d4-71ed582a1a7d, record_title: "Types cross between engines' standards through two manifest fields and one rule of the selection check, never a hand-written dependency"}
  - {record_kind: decision, record_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, record_title: "Principles are records defined once, Decisions name the principles that ground them, and tensions are declared between two"}
  - {record_kind: decision, record_uuid: 2d29a78e-0d6f-4cf1-8f3e-201532cd4052, record_title: "A grant names a standard module's signing capability bare where the module is selected, and qualified by its slug anywhere"}
---

# Standard modules

How a standard module (a released, versioned set of standards an engine or workspace selects) is written, released, required and cited, and how standards of different engines meet in one lock. A session reads it before it writes or changes a standard module, a release or a selection. The fields, commands and failures are in `artifact-types/registry.md` § Standard Module Manifest, § Slots, § Types Across Engines and § Standard Module Selection and Lock; this guideline says how to use them. The tool is `engine-module` (also installed as `engine-standard-module`; `task module`, or `task standard-module`).

## Releases

- A standard module's version lives only in its release tag, `{module_slug}-{MAJOR.MINOR.PATCH}`; no file carries it. A selection pins a standard module by that tag or by a full commit (`MODULE_MANIFEST`, and `engine-module` refuses any other `rev`, another standard module's tag included).
- When a pin moves, `engine-module lock` lists each statement whose text changed, appeared or went. Treat every listed statement as altered unless the publisher's release says it is a correction; re-check what cites it.

## Statements and Citations

- Every statement of a shared standard starts with its permanent identifier, `` `{module_slug}#{words}` ``, at the start of its line or list item. The words are never renamed or reused. A statement whose meaning moves past its identifier is retired: its identifier goes into the manifest's `retired_statements` and a new statement is added.
- Another standard module's statement is cited only by its identifier, in backticks; never by line, heading or quotation.
- A part cites only its own standard module or a standard module its standard module requires directly, so the standard module that cites names the one it cites under `requires` (`STATEMENT_CITATION`, where the standard module is written).
- When the lock is written, every cited identifier must resolve inside it and must not be retired; the refusal names the citing standard module, the identifier and both states.

## Requirements

- `requires` has one meaning: this standard module cites statements of that one, or keys a conditional part to it. Name a standard module there for no other reason.
- Never select by hand what a selected standard module requires: `engine-module lock` and `add` bring it in, at the release a selection or bundle pins, else at its newest release, and the lock says which standard module required it. Select it yourself only to pin it differently.
- No standard module requires itself, directly or through others (`MODULE_REQUIRES` where standard modules are written; `engine-module lock` everywhere).
- Depth is not capped. Lint reports each standard module's depth and closure size as a notice (`MODULE_DEPTH`); a standard module whose closure hands a session more than it needs is split or trimmed by its publisher.

## Classification and Placement

- A standard module's `classifications` name its domains (lines of work, never the form of what is produced) and, keyed by the name the publisher's `registries/domains.md` gives it, its values of each domain's sub-classification (a stack, for `technology`). A standard that holds in every line of work carries no domain.
- In a publishing repository that sets `module_placement_root`, a standard module sits at `result-kind/` when it defines a result kind; else under one of its domains, then its one variant or `general/`; else under `general/`. A directory past 100 entries splits by single letters, one at a time (`MODULE_CLASSIFICATION`).
- A slot that takes `one-per-variant` holds one general standard module and one per variant; a standard module with several variants counts for each.

## Types Across Engines

- A standard module that defines a type value lists it under `provides_types` with the engines that must act on it. Which engines act on a type is stated there, once; adding an engine edits that standard module and no other.
- A standard module that says how to build a value lists it under `fulfils_types` for one engine, with `variant_slug` only where fulfilments for different variants differ. If it cites the type's definition, it requires the providing standard module.
- Never write a dependency between engines' standards by hand. The lock check pairs them: for every provided value and every engine working there that acts on it, exactly one standard module in force fulfils it, one per variant where fulfilments name one; a value has one provider; a fulfilment with no provider is a notice.
- A design uses only values its lock provides. Run `engine-module types --uses …` (or the engine's own check, which calls the same function) whenever a design changes, as well as when the lock does: a new value in a design can make a valid lock insufficient.

## Signing a Standard Module's Kinds

- A sealed kind a standard module declares names the capability that signs it in its `signed_by`, and that is the capability's only registration: the module keeps no capabilities registry of its own, and the kernel's `registry:capabilities` never lists it. Name a capability for the act on the kind (`confirm-use-case`), so a group can grant it without granting the kernel's broader ones.
- Where the module is selected, its capability is known like the kernel's: a grant there names it bare, and lint and `engine-record` accept it. A grant held where the module is not selected, the group's members-and-grants workspace among them, names it as `{module_slug}/{capability}`, which entitles a mark only on that module's kind where the module is selected (`guideline:members-and-grants` § Grants).
- `engine-record ratify` and `sign-statement` and `engine-review gate` read the kinds in force at the repository's root, the selected standard modules' included, as lint does, so they need the selected modules synced (`engine-module sync`). Why: `decision:2026-12-09-a-grant-names-a-standard-modules-capability-qualified-by-its-slug`.

## What a Selecting Repository May Change

- Never supersede, revise or retire a record inside a standard module you select (`RELATION_TARGET`). Disagree by an override record of your own.

## Principles

- A principle is a `principle` record, written once: in a principles standard module when a selectable standard rests on it, in an engine's repository when only that engine's conduct does; never in a standard's own standard module. A principles standard module requires nothing but a broader principles standard module, and a standard that cites a principle requires its principles standard module directly. Two standard modules defining one principle slug cannot be locked together.
- Each standard's parts and each Decision name the principles they realize under `principles`; a sentence that restates a principle is replaced by the reference (`guideline:writing-records` § Principles).
