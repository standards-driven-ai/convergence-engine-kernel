---
change_uuid: 01a27cea-df39-76bc-9803-6bef22720e4b
change_slug: the-context-tool-shows-a-living-record-since-cited
title: "The context tool shows what changed in a living record since it was cited"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
covers_documents: [{document_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, effect: altered}, {document_uuid: 432ca2fd-9c13-410b-82f8-374385b0f3a2, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
conforms_to:
  - {document_kind: guideline, document_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, document_title: "Finding Context", section: "Following a Citation to a Living Document", version: v1+720e4b}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The context tool shows what changed in a living record since it was cited

## Change

`engine-context-retrieval since-cited` shows, for each relationship to a living record, the diff from the text at the cited version to the current text, and the Changes between, marked altering or correcting; it gives each record's current text whole once, and with `--known <session>` names one the session already holds instead. `gather --since-cited` gives a bundle and its cited past versions in one call. `decision:2026-12-15-the-context-tool-shows-what-changed-in-a-living-document-since-it-was-cited`, which this Change adds, is revised in place, since it has not merged: to rule diffs by default; to list a living record cited as a plain ID, in the body or as a string in a front-matter field, as naming no version; and to read the pinned kernel's records in a local kernel clone given by `--kernel-clone`. Those two, and the citation version form the view reads, are built under `change:a-citation-names-its-version-by-number-or-pending-change`.

This Change also carries every alteration of `guideline:finding-context` in this pull request, since one record is altered by one Change in a pull request:

- § Following a Citation to a Living Document, for the view above, with `--kernel-clone`;
- citations written in a record's text: `gather edit-record` lists every record the subject cites, in a field or in its text, and `trace`, `cited-by`, `since-cited` and `gather edit-record` follow a citation written in the text, built under `change:a-citation-names-its-version-by-number-or-pending-change`;
- the tool's other additions on this branch: many subjects in one call (§ Asking About Many Subjects at Once), `gather artifact` and `gather change` with the work list that uses them, the manifest first with `read <item…>`, caller-named sessions with `--known`, and commits and their Changes in § What the Tool Reads, with rule 4 naming a tool that answers one subject at a time as a gap;
- items kept by UUID and shown by ID; § Reading a Document at Several Versions (`read <record>@<version>…`, one version whole and the rest as diffs, versions read set-based); a squash split by each Change's `changed_paths` where squash merging is on; and commits naming no Change grouped as one `before Changes` item;
- recipes whose set is decided giving their texts within the group's text budget and exploratory ones their manifest, with `--text` and `--manifest` and the call log that tunes the budget; a migration Change counted whatever its size, with `--list-migrated`; and since-cited's diffs by default with `--known`.
- the sections each commit altered in § What the Tool Reads, shown beside each commit of a Change and, for a living record, each section with the Changes that altered it, built under `change:a-change-shows-the-sections-it-altered`, with its draft Decision named for that part in `backs_section`.
- in § Ask the Tool by Task and § Asking About Many Subjects at Once: a Change's commits folded under it, one line each, a commit's line naming only the asked paths it changed where the answer was asked about paths, and `--known` on `gather` leaving out manifest rows the session was listed unchanged, built under `change:the-context-tool-follows-files-to-their-changes`.

The guideline's `governed_by` names, in `backs_section`, the Decisions this request adds for each part it changed (`CHANGED_PART_BACKED`): § Following a Citation to a Living Document by `decision:2026-12-15-the-context-tool-shows-what-changed-in-a-living-document-since-it-was-cited`; § Ask the Tool by Task, § Asking About Many Subjects at Once, § Reading a Document at Several Versions, § What Each Kind of Work Needs and § Rules by `decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once`.

Later in the same request, § Asking About Many Subjects at Once tells an agent to ask once, up front, for every file the work will touch, in one call, and again only for files added later with `--known`, never one call per file; § Ask the Tool by Task states that `gather artifact` gives the Assumptions each file was committed under and that `gather edit-record` on an Assumption gives the files committed under it, not every file that rests on it, each present, moved or gone. The mechanism is `change:an-assumptions-files-come-from-its-commits-and-it-names-its-gap`; both parts are backed by `decision:2026-12-29-an-assumptions-files-come-from-the-commits-that-name-it-and-it-names-its-gap` in `backs_section`.

§ What the Tool Reads states that commits are ordered newest first by history, never by commit time (`change:the-context-tool-follows-files-to-their-changes`).

**A part as last ratified.** § Reading a Part as Last Ratified, and its row in § Ask the Tool by Task, describe `read --ratified`, built under `change:a-migration-makes-a-version-and-the-tools-show-it`, with its draft `decision:2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text` named for both parts in `backs_section`.

**Only what was asked.** § Ask the Tool by Task, § Asking About Many Subjects at Once, § Following a Citation to a Living Document and § What Each Kind of Work Needs state that `gather artifact` gives the Changes and Assumptions behind the asked paths and nothing else by default, that `gather assumption` gives only the files committed under an Assumption, present, moved or gone, that commit rows come only with `--commits` and never name every path of every commit, that every manifest is held to the manifest budget with `--all-rows` and the friction-disclosure notice, and that what only migrated a record is left out, counted, with `--migrations` (replacing `--list-migrated`) and `engine-versions diff` to see it; built under `change:the-context-tool-follows-files-to-their-changes`, with its draft `decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once` named for § Following a Citation to a Living Document in `backs_section`.

## Rationale

The maintainer ruled that the context tool give this view when it follows a relationship to a living record, and later that it give the diffs by default, the current text whole only where the session does not already hold it. The cited version is read by one function, `versions.queries.cited_commits`, because the citation's form was not yet ruled when the view was built; the form was ruled later in the request and built under `change:a-citation-names-its-version-by-number-or-pending-change`, which changed that function. The guideline's other alterations follow the tool's behaviour, built under `change:the-context-tool-follows-files-to-their-changes` and decided in `decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once`; the maintainer ruled that this one Change keep them all until a later consideration rules on folding. The maintainer later accepted that a part changed under a draft Decision stays draft until that Decision is ratified, with its last ratified text and its latest both available from the tools.

## Consequences

`trace --follow` points to the view when it reaches a living record. A reader of the guideline finds each behaviour of the tool on this branch in it, and the guideline's history names one Change for this pull request.
