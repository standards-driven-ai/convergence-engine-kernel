---
change_uuid: 01a28289-107b-7606-a6b8-207b7a3565d5
change_slug: a-citation-names-its-version-by-number-or-pending-change
title: "A citation names its version by number, or by its Change while unmerged"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control, vocabulary]
covers_documents: [{document_uuid: 9867779f-ed75-4379-9b3a-ad0267db1940, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
conforms_to:
  - {document_kind: guideline, document_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, document_title: "Versioning", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A citation names its version by number, or by its Change while unmerged

## Change

A citation names the version it read in `version`: `v{n}` once merged, or `v{base}+{tag}` while the Change that makes it is unmerged, the tag being the end of the Change's UUID. The kernel parses and resolves both, lint checks them (`CITATION_VERSION`, `CITATION_PENDING`, `CITATION_UNRESOLVED`), `engine-versions cite` prints the form to write, and `engine-versions number-citations` (or `engine-migrate --number-pending-citations`, off by default) writes the number once the Change merges. `read_after_change_uuid` is retired, and so is `read_at_commit`: lint refuses it on a citation or a result (`READ_AT_COMMIT`), the `read-at` command and its query are removed, and `engine-migrate` rewrites each one as the version it named, leaving any it cannot tell. Each `v{n}` names one state, the record's n-th version. The since-cited view lists living records cited as plain IDs, in the body or as strings in front-matter fields, as naming no version, and reads the pinned kernel's records in a local kernel clone given by `--kernel-clone`; `gather edit-record` lists every record the subject cites, in a field or in its text. `decision:2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change` is added. `guideline:versioning` § Citations states the form under `change:a-change-names-its-request-and-recording-engine`, the Change altering it in this pull request, and `guideline:finding-context` states the context tool's part under `change:the-context-tool-shows-a-living-record-since-cited`.

One commit of this Change also carries code of `change:a-living-standard-takes-its-standing-from-its-decisions`, since it shares files with the retirement of `read_at_commit`: a Decision's entry may name in `backs_section` the part of a standard it backs, `STANDARD_BACKED` checks each part, and `show` lists each named part's standing.

The draft `decision:2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change` is revised in place, since it has not merged, to say the rewrite's `migrated` makes a version of each citing record but no citation of it out of date (`decision:2026-12-29-a-migration-makes-a-version-and-the-tools-show-a-changes-diff-and-a-parts-ratified-text`).

## Rationale

The steward's request asked for the citation version form once it was ruled: numbers for merged versions, a Change tag for pending ones, a rewrite after merge, and the two since-cited gaps that waited on the form. A citation names a version, never a commit, as the maintainer ruled, so `read_at_commit` is retired rather than kept beside the form, and each number names exactly one state.

## Consequences

Citations are short and show their order. A citation of an unmerged Change carries a warning until the rewrite runs, and one whose Change was abandoned blocks lint on the default branch. Versions made before Change records are cited as `v1` with no Change.
