---
change_uuid: 01a2d483-a1f1-777d-a1e4-67549b112af3
change_slug: new-fact-takes-cites-source
title: "new fact takes --cites-source, named for the field it fills"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [vocabulary]
written_by: {agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: high}
covers_documents: [{document_uuid: 7ffa248f-b360-42c7-b71d-75a6f492ef03, effect: added}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: 4cf8f1be-76fd-4192-94f1-749c76d4e27a, effect: retired}, {document_uuid: 01a2d349-3846-70f3-a110-febe1958cce8, effect: migrated}]
requested_in: member-request
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
---

# new fact takes --cites-source, named for the field it fills

## Change

Adds `decision:2027-01-02-each-of-the-document-tools-flags-is-named-for-the-field-it-fills`, revising § Decision of `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` and of `decision:2026-12-04-a-source-records-its-form-where-it-came-from-and-its-standing`. This Change builds its first rule: `engine-document new fact` takes each cited source by `--cites-source`, named for `cited_sources`, and refuses `--source` with exit 2, naming `--cites-source`. A source's `source` field is named `obtained_from`, and `new source` takes `--obtained-from`, refusing `--source` with exit 2 the same way: the kind, its template and each form's template part, and `artifact-types/registry.md` § Source move with it, and the step `sources-name-where-they-were-obtained-from` raises each source from version 3 to 4, the kernel's one source included. `artifact-types/registry.md` § Fact quotes the new flag. It closes `backlog:one-name-per-meaning-for-the-document-tools-source-flag` by deleting it. Tests: `tests/test_facts.py`, `tests/test_utc_dates.py`, `tests/test_sources.py`, `tests/test_migration_steps.py` and the source tests that write the field. The removal of `ratify --source` and of the mark's `source` is a Change of its own.

## Rationale

The maintainer asked for the naming pass on the document tool's `--source` flags before the first release tag; the maintainer approved the Decision, and a clearer name for a source's `source` field with every change the rename requires.

## Consequences

A flag of `new fact` or `new source` now has the name of the field it fills. A caller passing either `--source` is stopped with the new name. The standards repository's use-case check reads a stored capture's `source` until it takes this kernel.
