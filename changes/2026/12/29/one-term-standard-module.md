---
change_uuid: 01a2c003-066e-73b4-8972-e592a2f55db6
change_slug: one-term-standard-module
title: "One term, standard module: the standards package is retired"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [standard-modules, vocabulary]
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_records: [{record_uuid: 88294f26-be96-4ec4-a03b-4eff6c48851d, effect: added}, {record_uuid: 07f8b66f-fcf7-4f50-bdff-f74b8adef425, effect: added}, {record_uuid: 423a5a7a-9e59-4f69-81bb-058f8205ff48, effect: altered}, {record_uuid: c9f0b19c-0748-4ba5-a8d2-5876e015040f, effect: altered}, {record_uuid: caa73328-4f82-42eb-a609-68ee87951f18, effect: altered}, {record_uuid: 976cda7a-d97c-45ae-a20b-3a65d985b01c, effect: altered}, {record_uuid: 19556d23-3f29-4933-bf35-2675293e9d22, effect: altered}, {record_uuid: 4a3d914f-2ba6-42f7-815a-f3851df89d17, effect: corrected}, {record_uuid: 5b39cb82-cd42-4f02-918c-006b358e1917, effect: corrected}, {record_uuid: 164f5f53-e066-4a31-9932-757120b424cc, effect: migrated}, {record_uuid: 561792f9-0186-47b5-a3b1-a907fc6bce10, effect: migrated}, {record_uuid: a1e586f1-e906-4e2b-a813-3219980dc425, effect: migrated}, {record_uuid: 49d256bb-15e3-4a5c-ba33-6bfdf1036aad, effect: migrated}, {record_uuid: 474336cb-7a45-4080-aae7-8e37206bf69a, effect: migrated}, {record_uuid: 1116b820-1b0f-400e-94a6-c09163c64d54, effect: migrated}, {record_uuid: 5558c399-d7d2-4643-a4a1-5876bd7a948d, effect: migrated}, {record_uuid: 7e271003-4b09-454a-b754-b44f5a66676b, effect: migrated}, {record_uuid: 924c2be1-0fe2-49a8-ba31-c85fae2bb544, effect: migrated}, {record_uuid: 3eb332d9-8e05-4f7b-9f22-c7d43cb8f89e, effect: migrated}, {record_uuid: 2775ed87-b2a6-43cb-95f3-c249c62952d4, effect: migrated}, {record_uuid: a596b981-203d-4532-98d2-ab64ff7308a3, effect: migrated}, {record_uuid: e545cdcb-6895-4522-8beb-f674df40b676, effect: migrated}, {record_uuid: 4c39644f-0e75-448e-8b10-997b01966700, effect: migrated}, {record_uuid: fe7ab568-c5de-48b0-8388-75f00818b7bb, effect: migrated}, {record_uuid: 379b978a-8a94-490d-ad0b-8c942db859e8, effect: migrated}, {record_uuid: 446435f8-0437-4134-a537-ff2619464daf, effect: migrated}, {record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, effect: migrated}, {record_uuid: 37fc5597-ec67-441f-80a3-f0d70994d674, effect: migrated}, {record_uuid: eadd0fa1-42f0-4e8f-8585-0651f370a2d0, effect: migrated}, {record_uuid: a68225cc-043a-44a1-85d4-71ed582a1a7d, effect: migrated}, {record_uuid: 2d29a78e-0d6f-4cf1-8f3e-201532cd4052, effect: migrated}, {record_uuid: 6410e4fe-75a8-4dd3-8e4a-ffab63839199, effect: migrated}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records", section: "Decisions", version: v1+237837}
  - {record_kind: guideline, record_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, record_title: "Shapes and Migrations", section: "Migrating", version: v1+136a42}
---

# One term, standard module: the standards package is retired

## Change

`registry:terms` drops the term `standards-package`, and its `module` row no longer speaks of combining standard modules into a package, and "standards package" leaves the kernel's living records: `guideline:repository-routing` § Selecting, Combining and Overriding Standards speaks of standard modules, `CLAUDE.md` of a selected standard module, `backlog:conflicts-among-combined-standards` of standard modules and of publishing a composition, and `backlog:release-identity` of standard modules listed by their `module_uuid`; its title moves with `engine-record retitle`, which rewrites the copies in `backlog:agent-credentials-and-signing` and `backlog:engine-maturity-rating` and leaves the sealed Decisions' copies. `registry:concerns`'s `standards-packages` becomes `standard-modules`, and the migration step `concerns-name-standard-modules` (fixtures and tests both ways) renames the value in every record's `concerns`; `engine-migrate` ran it over the kernel's records, listed here as `migrated`. The draft Decision `decision:2026-12-28-one-term-standard-module-and-the-standards-package-is-retired` is added, revising the two sealed Decisions that ruled on packages, and `backlog:curated-compositions-of-standard-modules` records curated, tested, versioned compositions of standard modules for a purpose.

## Rationale

The maintainer ruled one clear term, standard module, with the standards package retired from the terms and from every use in the kernel, and a backlog item for compositions of standard modules a non-specialist can choose as a whole, named when it is built. No code, template, scaffold file or configuration key named the package (searched 2026-12-28), so only the concern value is a stored value that changes, and it moves by a migration step as `guideline:shapes-and-migrations` § Migrating requires; a value changes, not a key or a type, so no schema version rises, as with `living-records-store-no-draft-standing`. The Decision records why, as `guideline:writing-records` § Decisions asks. Sealed Decisions keep their text and titles, as the record of what was ruled when.

## Consequences

Readers meet one term for what a repository selects. Every repository holding the concern value renames it at its next kernel pin move by `engine-migrate`, and changes its own prose by hand. The sealed Decisions' slugs, titles and text keep "standards package"; whether to correct them in place is put to the maintainer.
