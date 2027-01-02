---
change_uuid: 01a2bff3-8952-7178-a5f4-f45edbdb2727
change_slug: a-migrating-change-gives-way-when-citing-a-version
title: "Citing a record, a Change that only migrates it gives way to the one that alters it"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: cce0ca55-d384-480d-8ab7-71cc98bd7616, document_title: "Versioning", section: "Citations", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# Citing a record, a Change that only migrates it gives way to the one that alters it

## Change

When several open Changes cover a record and exactly one of them does more than cover it as `migrated`, `engine-versions cite` with no `--change`, and every tool that writes a citation through it (`engine-review write-reviewers` among them), cites that one's pending version instead of refusing. Where none or several do more than migrate it, a Change must still be named. Tests cover both, a Change that migrates a different record, and reading the migrating coverage from the open Change records.

## Rationale

A record that one open Change of this request migrated and another altered could not be cited without naming a Change, so `engine-review write-reviewers --check` failed for a guardrail migrated by one Change and altered by another, and no commit could pass. A migration raises no number (`guideline:versioning` § Citations, 4), so the altering Change is the only one whose version a new citation can mean.

## Consequences

A guardrail or other record migrated earlier in a pull request can be altered later in it, and its reviewer rewritten, without naming a Change by hand. Nothing changes where a single Change covers the record.
