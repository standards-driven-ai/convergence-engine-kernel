---
change_uuid: 01a2d483-a1f1-777d-a1e4-67549b112af3
change_slug: new-fact-takes-cites-source
title: "new fact takes --cites-source, named for the field it fills"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [vocabulary]
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
covers_documents: [{document_uuid: 7ffa248f-b360-42c7-b71d-75a6f492ef03, effect: added}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: 4cf8f1be-76fd-4192-94f1-749c76d4e27a, effect: retired}]
requested_in: member-request
---

# new fact takes --cites-source, named for the field it fills

## Change

Adds `decision:2027-01-02-each-of-the-document-tools-flags-is-named-for-the-field-it-fills`, unratified, revising § Decision of `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`. This Change builds its first rule: `engine-document new fact` takes each cited source by `--cites-source`, named for `cited_sources`, and refuses `--source` with exit 2, naming `--cites-source`; `new source --source` stays. `artifact-types/registry.md` § Fact quotes the new flag. It closes `backlog:one-name-per-meaning-for-the-document-tools-source-flag` by deleting it. Tests: `tests/test_facts.py`, `tests/test_utc_dates.py`. The removal of `ratify --source` and of the mark's `source` is a Change of its own.

## Rationale

The maintainer asked for the naming pass on the document tool's `--source` flags before the first release tag; the Decision's text waits for the maintainer's approval.

## Consequences

A flag of `new fact` now has the name of the field it fills. A caller passing `new fact --source` is stopped with the new name.
