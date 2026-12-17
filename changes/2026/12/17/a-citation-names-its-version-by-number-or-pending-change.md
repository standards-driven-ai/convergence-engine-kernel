---
change_uuid: 01a28289-107b-7606-a6b8-207b7a3565d5
change_slug: a-citation-names-its-version-by-number-or-pending-change
title: "A citation names its version by number, or by its Change while unmerged"
record_schema_version: 2
scope: repository
concerns: [change-control, vocabulary]
covers_records: [{record_uuid: 9867779f-ed75-4379-9b3a-ad0267db1940, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
recorded_by_engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb
conforms_to:
  - {record_kind: guideline, record_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, record_title: "Versioning", version: v1+0291ef}
---

# A citation names its version by number, or by its Change while unmerged

## Change

A citation names the version it read in `version`: `v{n}` once merged, or `v{base}+{tag}` while the Change that makes it is unmerged, the tag being the end of the Change's UUID. The kernel parses and resolves both, lint checks them (`CITATION_VERSION`, `CITATION_PENDING`, `CITATION_UNRESOLVED`), `engine-versions cite` prints the form to write, and `engine-versions number-citations` (or `engine-migrate --number-pending-citations`, off by default) writes the number once the Change merges. `read_after_change_uuid` is retired. The since-cited view lists living records cited in the body as plain IDs as naming no version, and reads the pinned kernel's records in a local kernel clone given by `--kernel-clone`.

## Rationale

The steward's request asked for the citation version form once it was ruled: numbers for merged versions, a Change tag for pending ones, a rewrite after merge, and the two since-cited gaps that waited on the form.

## Governing Standards

- `guideline:versioning` § Citations, at the version this request's Change B makes (`v1+0291ef`), states the form and the checks; `decision:2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change` records why.

## Consequences

Citations are short and show their order. A citation of an unmerged Change carries a warning until the rewrite runs, and one whose Change was abandoned blocks lint on the default branch. Versions made before Change records are cited as `v1` with no Change.
