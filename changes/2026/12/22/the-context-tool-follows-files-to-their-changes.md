---
change_uuid: 01a29fd7-ded6-708b-b28a-b10b181166c0
change_slug: the-context-tool-follows-files-to-their-changes
title: "The context tool follows files to the Changes that made them, and answers many subjects at once"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [efficiency, change-control]
covers_records: [{record_uuid: fcee6b00-3492-493a-bb92-6bc199cbabe5, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5}
conforms_to:
  - {record_kind: guideline, record_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, record_title: "Changes and Commits", section: "Which Change a Commit Belongs To", version: v1+957424}
  - {record_kind: guideline, record_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, record_title: "Finding Context", section: "Rules", version: v1+720e4b}
---

# The context tool follows files to the Changes that made them, and answers many subjects at once

## Change

`engine-context-retrieval` reads commit trailers into its index and answers many subjects in one call. The index holds each commit HEAD reaches, the Changes it names and the paths it changed, with renames; `gather artifact <path|directory|glob…>` gives the Changes that made those files, and `gather change <change…>` a Change's bundle (what it covers with effect and version, `conforms_to` at its versions, `relies_on_assumptions`, `resolves_objections`, its commits and paths, patches with `--diffs`); `edit-record` and `change-impact` list the Changes that made the subject. `governs`, `cited-by`, `reach`, `trace`, `since-cited`, `show`, `read` and `gather` take many subjects, resolved and answered in set-based queries; several subjects give a normalized answer, edges and each item once; `gather` gives a manifest first (`--text` for the texts), `read` gives many items' texts, and `--known <session>` leaves out texts a session already holds. Items are kept by the record's UUID and shown by its ID. Version questions read the version index set-based (`versions.queries.record_histories`, `cited_commits`), and `read <record>@<version>…` gives one version whole and the rest as diffs (`--against`, `--whole-versions`). A Change with 20 or more `migrated` records gives them as a count and says it is a migration Change. Where squash merging is on, a squash's paths are split by each Change's `changed_paths`. Commits naming no Change are one `before Changes` item. The index's schema version is raised, so it is rebuilt once.

## Rationale

The steward's request asked for the context tool to follow a file to its Changes from the trailers every commit carries, with no metadata in code files, and for many subjects in one call without N+1 queries or repeated items (`decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once`). The trailers are read as `guideline:changes-and-commits` § Which Change a Commit Belongs To defines them, a squash commit with none belonging to the Changes whose records it adds; the gap the tool had is fixed in the tool, as `guideline:finding-context` § Rules says a gap is. The maintainer's later rulings on that tool are built here too and recorded in the same draft Decision, which this Change adds: read versions once for all records, with diffs by default; key items by UUID; count a large migration Change's records; split a squash by `changed_paths` where squash merging is on; and group commits before trailers as one item. The guideline's own text for these commands is altered under the Change already altering it in this pull request, since one record is altered by one Change in a pull request.

## Consequences

A session asks about every file or record it touches at once and gets each item once: on the kernel's own history a hundred files made by nine Changes took 23 queries and about 33,000 tokens, against 2,292 queries and about 1.6 million tokens asked one at a time. `gather` callers that need the texts in the same answer add `--text`. Version reads no longer grow with the records asked about, a migration Change no longer crowds an answer, and the index is rebuilt once more for the squash split.
