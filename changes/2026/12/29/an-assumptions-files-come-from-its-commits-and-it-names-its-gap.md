---
change_uuid: 01a2c0d5-6caf-77dc-9127-78abf1125879
change_slug: an-assumptions-files-come-from-its-commits-and-it-names-its-gap
title: "An Assumption's files come from the commits that name it by trailer, and it names where its gap is"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records, change-control, session-conduct]
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_records: [{record_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634, effect: added}, {record_uuid: 774d2da2-0199-406b-b87e-c3267d9a4b54, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {record_kind: guideline, record_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, record_title: "Changes and Commits", version: v1+957424}
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records", section: "Decisions", version: v1+237837}
  - {record_kind: guideline, record_uuid: 3e81f040-7705-4ef7-bfac-20cf26673242, record_title: "The Standard for a Record Kind", version: v1+509997}
  - {record_kind: guideline, record_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5, record_title: "Configuration", version: v1+509997}
  - {record_kind: guideline, record_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, record_title: "Shapes and Migrations", version: v1+136a42}
---

# An Assumption's files come from the commits that name it by trailer, and it names where its gap is

## Change

`decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap` is added, with `backlog:signal-standards-gaps-to-the-repository-that-owns-the-standard`.

- **The trailer.** A commit names each Assumption its changes rest on in a `Relies-On-Assumption-UUID` trailer. The `commit-msg` hook keeps it, refuses one naming no Assumption record in the tree being committed or one on a clean merge, and gives a squash the trailers of the commits it folds in. `engine-record add-assumption-trailers COMMIT=ASSUMPTION…` adds one to an unpushed commit, signing a signed commit again, and never rewrites a pushed one.
- **The checks.** `engine-lint commits` gains `ASSUMPTION_TRAILER_RESOLVES` and `ASSUMPTION_TRAILER_RELIED_ON`.
- **The context tool.** The index reads the trailer into each commit's row. `gather artifact` shows the Assumptions each file rests on, `gather change` the Assumptions each commit names, and the new recipe `gather assumption` an Assumption with the Changes that rely on it and its files, each with the commit it starts at, Change and Assumption records left out.
- **The gap.** The Assumption kind gains `gap_in`, reference objects naming where the gap is, at schema version 2 with its other unreleased fields; `engine-record new assumption` takes `--gap-in UUID[=section:HEADING|=part:WORDS]` (repeat) and writes each reference at its version; lint gains `ASSUMPTION_GAP_IN`, which requires the field unless the owner's `advanced.assumptions.gap_in_optional` is on.

`registry:kept-relationship-field-names` gains `gap_in` under `change:records-cite-others-in-typed-fields`; `registry:configuration-keys` gains the two settings, and `artifact-types/registry.md` the field, under `change:a-change-names-its-request-and-recording-engine`; `guideline:assumptions-objections-and-waivers` the rules under `change:waivers-and-run-logs-type-their-values`; `guideline:changes-and-commits` § Assumption Trailers under `change:each-commit-names-its-change-by-trailer`; `guideline:finding-context` the up-front call under `change:the-context-tool-shows-a-living-record-since-cited`; and the lock Decision's rules on a dropped overturn and on where a danger setting is read under `change:a-live-assumption-is-locked-and-its-asks-are-kept`.

## Rationale

The maintainer ruled that an Assumption's links are kept by a commit trailer naming it, that the files and starting versions it relates to are derived from those commits, that no citation is asked of content, and that the gap is a typed field required for every gap kind, with settings for a member who wants it optional and for a member creating standards. The trailer follows `Change-UUID` in form, a key naming the relationship and the kind with `-UUID` for its value, and names the relationship `relies_on_assumptions` already names on the Change, since a commit's files rest on the Assumption rather than belong to it. The reading is kept in the index alone, so a later switch to another way of linking changes one reader. The field joins the unreleased schema version 2 and needs no step, as `guideline:shapes-and-migrations` allows for a shape not yet shipped; both settings are advanced and carry their friction and risk as `guideline:configuration` requires; the Decision follows `guideline:writing-records` § Decisions; the kind's field follows `guideline:record-kind-standard`; the trailer and its checks follow `guideline:changes-and-commits`.

## Consequences

An agent writes one trailer line per Assumption on the commits whose files rest on it, names where each gap is, and asks the context tool once for every file it will touch, where it now sees the Assumptions each file rests on. A trailer missed before a push cannot be added after it.
