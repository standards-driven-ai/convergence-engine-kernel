---
change_uuid: 01a27cea-d8a5-712c-be6b-6ecb900291ef
change_slug: a-change-names-its-request-and-recording-engine
title: "A Change names the records it covers, what asked for it and the engine that recorded it"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
covers_records: [{record_uuid: eff52fe4-81ef-4445-b9d5-4fda99dd7fd8, effect: added}, {record_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {record_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, effect: altered}, {record_uuid: 19bc8e43-66df-4e1a-b870-5a64572d3074, effect: altered}, {record_uuid: 234bd9d4-7beb-4f52-9fde-dd41eeb15579, effect: added}, {record_uuid: 06dcfea7-20e0-40d3-854f-83bf358389a2, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
conforms_to:
  - {record_kind: registry, record_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, record_title: "Record Kinds and the Record Header", section: "Change", version: v1+0291ef}
  - {record_kind: registry, record_uuid: eff52fe4-81ef-4445-b9d5-4fda99dd7fd8, record_title: "Change Origins", version: v1+0291ef}
  - {record_kind: registry, record_uuid: 19bc8e43-66df-4e1a-b870-5a64572d3074, record_title: "Configuration Keys", version: v1+0291ef}
  - {record_kind: guideline, record_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, record_title: "Changes and Commits", section: "Merge Policy", version: v1+957424}
  - {record_kind: guideline, record_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, record_title: "Shapes and Migrations", version: v1+136a42}
---

# A Change names the records it covers, what asked for it and the engine that recorded it

## Change

This Change alters four records: the change kind's part of `artifact-types/registry.md`, `registry:configuration-keys` and `guideline:versioning`, and the rest of `artifact-types/registry.md`, whose alterations by other Changes in this pull request it carries. It adds `registry:change-origins`, `registry:change-effects` and its draft Decision, `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-recorded-it`.

**The change kind** (`artifact-types/registry.md` § Change, `record-kinds.yaml` and the Change template):

- It gains `requested_in`, a value of `registry:change-origins` or a reference object to a record, and `request_uuid`, only with `requested_in: member-request` (`CHANGE_REQUEST_LINK`); lint reads `registry:change-origins` among the vocabularies no field names.
- `covers_records` lists each record the Change's commits touch, never an index registry, with an effect from `registry:change-effects`: `added`, `altered`, `corrected`, `superseded`, `retired` or `migrated`, a kernel migration's mechanical touch, which the version index ignores. Lint reads the effects once per Change from that registry.
- `changed_paths` becomes optional, and it and `branch_commits` are stored only where squash merging is allowed (`CHANGE_PATHS_POLICY`); elsewhere sign-off reads a Change's paths from the commits that name it. Storing `branch_commits` is built under `change:each-commit-names-its-change-by-trailer`.
- `conforms_to` replaces `cites_decisions`: the standards the Change applied, at their versions, and a Decision only with `no_standard_reason` (`CHANGE_CONFORMS_TO`). A Decision the Change creates is in `covers_records` as `added`.
- The Governing Standards section is removed; the Rationale says how a standard was applied where that is not obvious.
- `recorded_by_engine_uuid` was added and, in this same pull request, replaced by `recorded_by` (§ What Made a Record; `change:a-record-names-what-made-it`).

**`registry:configuration-keys`:** `changes_required`, on by default, and `squash_merge_allowed`, off by default, join `.engine-lint.yaml`; `advanced.context_text_budget_tokens`, the context tool's text budget for a recipe whose set is decided (`2000`, `4000`, `8000`, `16000` or `32000` estimated tokens, `4000` the default), joins § group-configuration.yaml (`decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once`). `advanced.recording` and `advanced.recording.delegate_brief` (`off`, `purpose-summary` or `full-brief`, `off` the default) join it too, `known_models` joins § .engine-harness.yaml, and § known-models.yaml is added (`change:a-record-names-what-made-it`).

**`guideline:versioning`:** a Change's effect is one of `registry:change-effects`, only `altered` raises a number, and `migrated` lists no version and makes no citation out of date. § Citations states the citation version form, `v{n}` or `v{base}+{tag}` while its Change is unmerged, its lint checks and the rewrite once the Change merges; that each `v{n}` names one state, a record made before Change records being `v1` at its state when versioning began; and that `read_at_commit` is retired, refused by lint and rewritten by `engine-migrate`. A citation's version is the one number a file stores. § A Record's Number also states that a backlog-only edit makes no version: a Change covering only backlog items raises none of their numbers and lists no version of them, and § The Index that a backlog item edited with no Change is no disagreement; the version index marks such a Change's rows as making no version (its format rises to 2, so every clone's index is rebuilt once), and the ruling is carried by `decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers`. The form is built under `change:a-citation-names-its-version-by-number-or-pending-change` (`decision:2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change`).

**The rest of `artifact-types/registry.md`**, each alteration built under the Change named:

- § The Record Header, rule 4, lists the field types whose values have a fixed form (`path`, `paths`, `commit`, `sha256`, `fingerprint`, `lint_check`), and § Assumption, Objection and Waiver states a waiver's typed fields and that the guardrail it names is one in force there, under a slug no other guardrail in force holds (`change:waivers-and-run-logs-type-their-values`).
- Rule 6 names a citation's `version`, `read_at_commit` no longer written (`change:a-citation-names-its-version-by-number-or-pending-change`), and names `backs_section`; § Computed Standing states that a living standard is in force part by part. Rule 7 states that a living record and a standard module's manifest never store `draft` (`STORED_STANDING`), in place of `DRAFT_AFTER_RATIFICATION` (both `change:a-living-standard-takes-its-standing-from-its-decisions`).
- Rule 8 restates `scope` as the part of the repository a record governs or is about, a mapping with `SCOPE_RESOLVES` and `CHANGE_SCOPE`; a ratification mark's `covered_as` names `standard_module_uuid`, and § Standard Module Manifest says a record inside a standard module has that module as its scope; § Procedure and Procedure Run cites `guideline:engine-extensions` § Procedures From a Standard Module by its new heading (`change:a-records-scope-names-what-it-governs-or-is-about`). `covered_as` also names `recorded_by_engine_uuid` (`change:grants-name-the-engine-that-recorded-a-change`).
- Rule 9 states that a field holding nothing is left out and a required field holds a value (`EMPTY_OPTIONAL_FIELD`; `change:records-leave-out-fields-that-hold-nothing`).
- Rule 10 and § What Made a Record state that a field naming a member as the one who did or supplied something is declared `attested_by_named_member` and counts only under that member's signed statement, `recorded_by`'s member form among them (`change:a-member-named-as-actor-counts-only-under-their-signed-statement`).
- Rule 11's naming of relationship fields and `cites_` fields is reworded to point to `pattern:relationship-field-names`, and § Decision states that a record supersedes only a record of its own kind (`change:records-cite-others-in-typed-fields`). That Change's own commits also alter this registry, replacing `related_records` and `related_paths` in the kinds' field lists; they are recorded there as `corrected`, since this is the record's altering Change in the pull request.
- § What Made a Record is added, with `recorded_by` on an Assumption, an objection and a backlog item, and then restated with three forms, the harness, the effort, a delegate's brief and known models; § Attestation and the `attestation` row of the kinds table are added (`change:a-record-names-what-made-it`); § Agent Definition and the `agent_definition` row of the kinds table are added (`change:agent-definitions-are-living-records`); § Assumption, Objection and Waiver states an Assumption's `overturned` mark (`change:an-assumptions-overturn-is-kept-as-a-mark`).
- Rule 6 states that a sealed record's reference may keep a title the record has held, that a deleted agent definition resolves for `recorded_by` from history, and how `engine-record retitle` retitles a record and reslugs it only where safe (`change:the-record-tools-retitle-and-reslug-a-record`).
- § Principle and Tension names a check built here: `PRINCIPLE_PLACEMENT` refuses a principle or a tension in the kernel's own repository, and a principle at a repository's home that a record inside one of its standard modules rests on or sets aside.
- § Principle and Tension states that a principle or a tension stands alone in a principles standard module (`PRINCIPLES_STAND_ALONE`) and that a tension's module defines or requires directly the principles it names (`TENSION_REQUIRES`) (`change:principles-and-tensions-stand-alone`), backed by `decision:2026-12-28-principles-and-tensions-stand-alone-and-a-tension-requires-the-principles-it-names` in `backs_section`.

`guideline:versioning`'s `governed_by` names, in `backs_section`, the Decisions this request adds for each part it changed (`CHANGED_PART_BACKED`): § A Record's Number by `decision:2026-12-15-a-change-names-what-asked-for-it-and-who-recorded-it` and `decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers`, § The Index by the latter, and § Citations and § Names by `decision:2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change`.

§ Computed Standing states that a pull request adding a Decision to a standard names it for each part it adds or changes, except a part only a correction changed (`CHANGED_PART_BACKED`).

The registry's `governed_by` names, in `backs_section`, the Decisions this request adds for each part it changed (`CHANGED_PART_BACKED`), among them `decision:2026-12-28-recorded-by-names-the-harness-a-delegate-and-a-known-model` for § What Made a Record, § Attestation and § Kinds.

## Rationale

The maintainer ruled the new Change fields, that stored paths and commits exist only where squash merging can destroy the commit-to-Change link, that a Change names the standards it applied rather than citing Decisions, which a standard comes between, and that the Governing Standards section, which duplicated `conforms_to`, goes. `changes_required` defaults on because Changes are required everywhere once supported. The other alterations were ruled later in the same request and are built under the Changes named; one Change alters a record in a pull request (`guideline:versioning` § A Record's Number, 4), so their text is carried here. `PRINCIPLE_PLACEMENT` checks what `decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` rules and nothing checked before. The change kind's shape changes follow `guideline:shapes-and-migrations`: the kind is at 2 on this branch and unshipped, so they join that rise, and `engine-migrate` stored `active` where the two registries added here stored a draft standing.

## Consequences

`CHANGE_REQUEST_LINK`, `CHANGE_PATHS_POLICY` and `CHANGE_CONFORMS_TO` check the fields; sign-off reads a Change's paths from its commits where it stores none, and a migration Change raises no record's number. The new fields are optional, so none raises a schema version of its own: the change kind rose from 1 to 2 in this pull request when `related_records` gave way to typed fields (`change:records-cite-others-in-typed-fields`), and `conforms_to`, the dropped section, `recorded_by` and the structured `scope` join that rise.
