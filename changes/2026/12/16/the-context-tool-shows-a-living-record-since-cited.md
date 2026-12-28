---
change_uuid: 01a27cea-df39-76bc-9803-6bef22720e4b
change_slug: the-context-tool-shows-a-living-record-since-cited
title: "The context tool shows what changed in a living record since it was cited"
record_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
covers_records: [{record_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, effect: altered}, {record_uuid: 432ca2fd-9c13-410b-82f8-374385b0f3a2, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5}
conforms_to:
  - {record_kind: guideline, record_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, record_title: "Finding Context", section: "Following a Citation to a Living Record", version: v1+720e4b}
---

# The context tool shows what changed in a living record since it was cited

## Change

`engine-context-retrieval since-cited` shows, for each relationship to a living record, the diff from the text at the cited version to the current text, and the Changes between, marked altering or correcting; it gives each record's current text whole once, and with `--known <session>` names one the session already holds instead. `decision:2026-12-15-the-context-tool-shows-what-changed-in-a-living-record-since-it-was-cited`, which this Change adds, is revised in place to rule diffs by default, since it has not merged.

This Change also carries every alteration of `guideline:finding-context` in this pull request, since one record is altered by one Change in a pull request:

- § Following a Citation to a Living Record, for the view above;
- the tool's other additions on this branch: many subjects in one call (§ Asking About Many Subjects at Once), `gather artifact` and `gather change` with the work list that uses them, the manifest first with `read <item…>`, caller-named sessions with `--known`, and commits and their Changes in § What the Tool Reads, with rule 4 naming a tool that answers one subject at a time as a gap;
- items kept by UUID and shown by ID; § Reading a Record at Several Versions (`read <record>@<version>…`, one version whole and the rest as diffs, versions read set-based); a large migration Change given as a count; a squash split by each Change's `changed_paths` where squash merging is on; and commits naming no Change grouped as one `before Changes` item;
- recipes whose set is decided giving their texts within the group's text budget and exploratory ones their manifest, with `--text` and `--manifest` and the call log that tunes the budget; a migration Change counted whatever its size, with `--list-migrated`; and since-cited's diffs by default with `--known`.

## Rationale

The maintainer ruled that the context tool give this view when it follows a relationship to a living record, and later that it give the diffs by default, the current text whole only where the session does not already hold it. The cited version is read by one function, `versions.queries.cited_commits`, because the citation's form was not yet ruled when this was built. The guideline's other alterations follow the tool's behaviour, built under `change:the-context-tool-follows-files-to-their-changes` and decided in `decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once`; the maintainer ruled that this one Change keep them all until a later consideration rules on folding.

## Consequences

`trace --follow` points to the view when it reaches a living record. When the citation's version form is ruled, that one function changes. A reader of the guideline finds each behaviour of the tool on this branch in it, and the guideline's history names one Change for this pull request.
