---
change_uuid: 01a2d46c-61ff-736a-83ca-78caa16e9769
change_slug: a-source-names-no-document-it-bears-on
title: "A source names no document it bears on, since links point one way"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: e2edbef0-5fb1-4f46-9aa9-91857558d348, effect: added}, {document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, effect: altered}, {document_uuid: 8e958df6-3068-4f1a-8bb6-3fdb129b84f0, effect: altered}, {document_uuid: 01a2d349-3846-70f3-a110-febe1958cce8, effect: migrated}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T03:13:07.424000Z"}
---

# A source names no document it bears on, since links point one way

## Change

Adds `decision:2027-01-02-a-source-names-no-document-it-bears-on`, unratified, revising the subjects by links of the two earlier source Decisions, and states it in `artifact-types/registry.md` § Source. The source kind in `document-kinds.yaml` drops `bears_on_decisions`, `bears_on_changes` and `bears_on_backlog_items` and rises from 1 to 2, with its template; the migration step `sources-name-no-subject` removes the three fields from a source's header and leaves the text after it as received, and migrates `source:the-assumption-link-measurement-as-signed`, which stays linked through the fact that cites it. `engine-document new source` loses `--bears-on`. `backlog:source-documents` says what a source is about is said by what cites it, and records as open whether Decisions, Changes and backlog items cite sources directly.

Tests: the kind declares no field pointing from a source, and a new source's header holds none (`tests/test_sources.py`); the command refuses `--bears-on`; lint reports each of the three fields on a source; the step removes each field, or two, or none, raises the version and leaves the received text, and leaves a later version, another kind and a template alone (`tests/test_migration_steps.py`, with fixtures); the source kind's version is 2 (`tests/test_document_schema_version.py`).

## Rationale

The maintainer ruled that a source points at nothing: links run one way so they cannot drift, and the documents that draw on a source are placed to say how it is relevant to them. Whether those documents cite a source directly or only through a fact stays with the maintainer, so no citing field is added. Removing fields a document held is a schema change, so `guideline:shapes-and-migrations` § Changing a Shape, 3 raises the kind's version. The Decision's text waits for the maintainer's approval.

## Consequences

A source's header says what was saved and where it came from, and nothing about what uses it. The assumption-link measurement is reached from the assumptions Decision through its fact.
