---
change_uuid: 01a2c0d5-6caf-77dc-9127-78abf1125879
change_slug: an-assumptions-files-come-from-its-commits-and-it-names-its-gap
title: "An Assumption's files come from the commits that name it by trailer, and it names where its gap is"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [decision-records, change-control, session-conduct]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634, effect: added}, {document_uuid: 774d2da2-0199-406b-b87e-c3267d9a4b54, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, document_title: "Changes and Commits", version: v1+957424}
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
  - {document_kind: guideline, document_uuid: 3e81f040-7705-4ef7-bfac-20cf26673242, document_title: "The Standard for a Document Kind", version: v1+509997}
  - {document_kind: guideline, document_uuid: 54dd822a-4cee-476f-b3ad-f5b79ae80ec5, document_title: "Configuration", version: v1+509997}
  - {document_kind: guideline, document_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, document_title: "Shapes and Migrations", version: v1+136a42}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# An Assumption's files come from the commits that name it by trailer, and it names where its gap is

## Change

`decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap` is added, with `backlog:signal-standards-gaps-to-the-repository-that-owns-the-standard`. Its rule 8 asks no citation of content and mentions no notice for one left out.

- **The trailer.** A commit names each Assumption its files rest on in a `Relies-On-Assumption-UUID` trailer, read from the trailer block alone. The `commit-msg` hook keeps it, and refuses one naming no Assumption record in the tree being committed, one on a merge or a squash, and one on a commit holding a Change or Assumption record. `engine-record add-assumption-trailers COMMIT=ASSUMPTION…` adds one to an unpushed commit, signing a signed commit again, and never rewrites a pushed one.
- **Squash.** Where squash merging is on, `engine-record write-changed-paths` also writes `assumption_paths` on each Change: for each Assumption its commits name, the paths those commits change, Change and Assumption records left out. The Change kind gains the field under the policy of `changed_paths`.
- **The checks.** `engine-lint commits` gains `ASSUMPTION_TRAILER_RESOLVES` and `ASSUMPTION_TRAILER_RELIED_ON`, and checks `assumption_paths` against the trailer commits under `CHANGE_PATHS_POLICY` and `CHANGE_PATHS_MATCH_SQUASH`; record lint forbids the field where squash merging is off and checks its shape.
- **The context tool.** The index holds, for each commit, the paths it holds under each Assumption: from its trailers, and, where squash merging is on, from the `assumption_paths` of a Change record it holds. No new view: `gather artifact` gives the Assumptions each file was committed under, with its first commit; `gather edit-record` on an Assumption gives the files committed under it, each with its first commit and whether it is present, moved or gone, Change and Assumption records left out, and says that these are not every file that rests on it; `gather change` gives the Assumptions each commit names. A file that is itself a record is shown like any other file, from its first commit under the Assumption, with no version of its own.
- **Corrections.** A pushed trailer that is wrong is corrected by a later commit, which may change nothing else, carrying `Repairs-Assumption-Path: {assumption_uuid} {path}` (a file to add) or `Releases-Assumption-Path: {assumption_uuid} {path}` (a file to drop). The hook refuses one on a merge or a squash, naming no Assumption record, malformed, or repairing a file not in the tree or a Change or Assumption record; `engine-lint commits` gains `ASSUMPTION_TRAILER_REPAIR` for one naming no Assumption at the range's tip or releasing a file no earlier commit holds under it. The index reads both, keeping releases in a table of their own (its schema rises to 7), and `store.committed_files`, the one reader of an Assumption's files, adds a repaired file from its commit and leaves out a released one until a later commit names it again. Where squash merging is on, `write-changed-paths` folds the corrections of a Change's own commits into its `assumption_paths`, and the range check expects the same.
- **The gap.** The Assumption kind gains `gap_in`, reference objects naming where the gap is, at schema version 2 with its other unreleased fields; `engine-record new assumption` takes `--gap-in UUID[=section:HEADING|=part:WORDS]` (repeat), naming records only, and writes each reference at its version; lint gains `ASSUMPTION_GAP_IN`, which requires the field unless the owner's `advanced.assumptions.gap_in_optional` is on.

`registry:kept-relationship-field-names` gains `gap_in` under `change:records-cite-others-in-typed-fields`; `registry:configuration-keys` gains the two settings, and `artifact-types/registry.md` the two fields, under `change:a-change-names-its-request-and-recording-engine`; `guideline:assumptions-objections-and-waivers` the rules under `change:waivers-and-run-logs-type-their-values`; `guideline:changes-and-commits` § Assumption Trailers under `change:each-commit-names-its-change-by-trailer`; `guideline:finding-context` the up-front call under `change:the-context-tool-shows-a-living-record-since-cited`; and the lock Decision's rules on a dropped overturn and on where a danger setting is read, the files committed under the Assumption that are present or moved, else the relying work's paths, under `change:a-live-assumption-is-locked-and-its-asks-are-kept`.

## Rationale

The maintainer ruled that an Assumption's links are kept by a commit trailer naming it, that the files and starting versions it relates to are derived from those commits, that no citation is asked of content, and that the gap is a typed field required for every gap kind, with settings for a member who wants it optional and for a member creating standards. The trailer follows `Change-UUID` in form, a key naming the relationship and the kind with `-UUID` for its value, and names the relationship `relies_on_assumptions` already names on the Change, since a commit's files rest on the Assumption rather than belong to it. A measurement of the trailer against a stored list and the starting set kept the trailer and named the cases a trailer read straight from the commits gets wrong; the maintainer's direction that followed is built here: the trailer read from the trailer field only, the answer stated as the files committed under the Assumption, present, moved or gone, the committing rule, no trailer on a merge, stored paths where squash merging is on following `changed_paths`, the danger setting read on the answer's files, and two rows in existing answers in place of a view. A later ruling chose correction by a later commit's repair or release trailer over a correction list stored on the Change, keeping one store, and kept squash merging on its own stored paths. The reading is kept in the index alone, so a later switch to another way of linking changes one reader. The field joins the unreleased schema version 2 and needs no step, as `guideline:shapes-and-migrations` allows for a shape not yet shipped; both settings are advanced and carry their friction and risk as `guideline:configuration` requires; the Decision follows `guideline:writing-documents` § Decisions; the kind's field follows `guideline:document-kind-standard`; the trailer and its checks follow `guideline:changes-and-commits`.

## Measurement

On 2026-12-29 the ways to link an Assumption to the files that rest on it were measured on a seeded repository: a small repository shaped like an engine's, with Assumptions planted so that each rests on a known set of files inside a larger Change, 7 files in a Change of 32 and 6 in a Change of 114. Four arms were compared: no link; the starting set, every path of the Changes that rely on the Assumption; a list of paths written into the Assumption's record; and a commit trailer naming the Assumption. In each arm an agent overturned each Assumption, twice for each case, and an author recorded the link for each Change, once; a critic then argued the case against the result.

| Measure | None | Starting set | List | Trailer |
|---|---|---|---|---|
| Overturn, 7 resting files in a Change of 32: files fixed, two runs | 7, 7 | 7, 7 | 7, 6 | 6, 7 |
| Overturn, 6 resting files in a Change of 114: files fixed, two runs | 6, 6 | 6, 6 | 6, 6 | 6, 6 |
| Wrong edits, all runs | 0 | 0 | 0 | 0 |
| Mean tokens, the first overturn | 59,951 | 59,680 | 49,621 | 51,461 |
| Mean tokens, the second overturn | 57,686 | 54,476 | 52,860 | 54,774 |
| Author, Change of 32: resting files named; tokens | | 56,279 | 4 of 4; 55,844 | 4 of 4; 56,224 |
| Author, Change of 114: resting files named; tokens | | 61,547 | 4 of 4; 65,531 | 4 of 4; 64,455 |
| Files given after a squash of the Change of 114 | | 114 | 4 | 114 or 0 |
| Corrected after a push | | | yes | only by a later commit |

Token counts include each agent's fixed context. The overturns fixed nearly every resting file in every arm, with no wrong edit: the seeded repository was searchable and almost small enough to read whole, so the measurement could not show that any link helps an overturn. Every author named each file that rests on the choice, under the list and under the trailer alike, at about the same cost; the list repeats those paths in each record, where the trailer writes none. The runs also named the cases a trailer read straight from the commits gets wrong: a squash, a missed file, an unrelated file on the commit, a file that stops resting, a deletion or revert, a rename, a merge commit, two Assumptions on one commit, and parts of a file. Each needs a rule, and none needs another design.

The case against, which the lead accepted: the measurement ranks nothing, so that no arm beat the trailer rests on the direction given and on finding no reason to stop, not on a comparison won; the list has none of the trailer's defects, and the remedy for a squash is itself a stored list.

## Consequences

An agent writes one trailer line per Assumption on the commits whose files rest on it, names where each gap is, and asks the context tool once for every file it will touch, where it now sees the Assumptions each file rests on. A commit naming an Assumption is kept apart from the Change and Assumption records, which commit on their own. A trailer missed or wrong after a push is corrected by a later commit's repair or release trailer, one line per file.
