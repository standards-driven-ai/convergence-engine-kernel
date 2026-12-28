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
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5}
conforms_to:
  - {record_kind: registry, record_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, record_title: "Record Kinds and the Record Header", section: "Change", version: v1+0291ef}
  - {record_kind: registry, record_uuid: eff52fe4-81ef-4445-b9d5-4fda99dd7fd8, record_title: "Change Origins", version: v1+0291ef}
  - {record_kind: registry, record_uuid: 19bc8e43-66df-4e1a-b870-5a64572d3074, record_title: "Configuration Keys", version: v1+0291ef}
  - {record_kind: guideline, record_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, record_title: "Changes and Commits", section: "Merge Policy", version: v1+957424}
---

# A Change names the records it covers, what asked for it and the engine that recorded it

## Change

The change kind gains `requested_in`, `request_uuid` and `recorded_by_engine_uuid`; `covers_records` takes its effects from `registry:change-effects`; `changed_paths` is stored only where squash merging is allowed; `changes_required` and `squash_merge_allowed` join `.engine-lint.yaml`. In the same request, `artifact-types/registry.md` § The Record Header names the field types whose values have a fixed form (`path`, `commit`, `sha256`, `fingerprint`, `lint_check`), and its § Assumption, Objection and Waiver states a waiver's typed fields and that the guardrail it names is one in force there, the pinned kernel's, a selected standard module's or the repository's own, under a slug no other guardrail in force holds (`decision:2026-12-22-a-waiver-names-what-it-waives-and-its-hashes-and-paths-are-typed`). `registry:configuration-keys` § group-configuration.yaml also gains `advanced.context_text_budget_tokens`, the context tool's text budget for a recipe whose set is decided, with `2000`, `4000`, `8000`, `16000` or `32000` estimated tokens and `4000` the default (`decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once`). `recorded_by_engine_uuid` is replaced, in this same pull request, by `recorded_by`, which `artifact-types/registry.md` § What Made a Record states (`change:a-record-names-what-made-it`). Its § The Record Header also states that a record supersedes only a record of its own kind (`decision:2026-12-15-a-record-cites-another-in-a-field-named-for-its-kind`). Its § Procedure cites `guideline:engine-extensions` § Procedures From a Standard Module by its new heading (`change:a-records-scope-names-what-it-governs-or-is-about`). And its § Principle and Tension names a check for where a principle lives, as `decision:2026-12-08-principles-are-defined-once-and-decisions-name-what-grounds-them` rules and nothing checked before: `PRINCIPLE_PLACEMENT` refuses a principle or a tension in the kernel's own repository, and a principle at a repository's home that a record inside one of its standard modules rests on or sets aside.

Later in the same request, § The Record Header, rule 10, and § What Made a Record state that a field naming a member as the one who did or supplied something is declared `attested_by_named_member` and counts only under that member's signed statement, `recorded_by`'s member form among them; the mechanism is `change:a-member-named-as-actor-counts-only-under-their-signed-statement`, and one Change alters this registry in the request, so its text is carried here. Its § Assumption, Objection and Waiver also states an Assumption's `overturned` mark (`change:an-assumptions-overturn-is-kept-as-a-mark`).

## Rationale

The maintainer ruled the new Change fields and that stored paths exist only where squash merging can destroy the commit-to-Change link. The waiver's typed fields, and that a waiver may name any guardrail in force, were ruled later in the same request, and so was the context tool's text budget, an advanced setting of the group's configuration; one Change alters each of these registries in the request, so their text is carried here.

## Consequences

`CHANGE_REQUEST_LINK` and `CHANGE_PATHS_POLICY` check the fields; sign-off reads a Change's paths from its commits where it stores none. These fields raise no schema version, since each is optional; the kind moves from 1 to 2 for `cites_decisions` (`change:records-cite-others-in-typed-fields`).
