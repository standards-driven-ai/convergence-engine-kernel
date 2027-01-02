---
change_uuid: 01a2cb5e-feb9-7371-b8ed-96038c4ca6d6
change_slug: backlog-records-a-test-suite-audit
title: "The backlog records an audit of the kernel's tests for redundant or unneeded ones"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [efficiency]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 1eb3aec3-b5d3-4342-8802-49da0294f8b1, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "Backlog Item", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The backlog records an audit of the kernel's tests for redundant or unneeded ones

## Change

The backlog gains `backlog:test-suite-audit`: an audit of the kernel's tests for redundant or unneeded ones, keeping every test added after a failing case.

## Rationale

The maintainer ruled that a test-suite audit be recorded as a backlog item, and that tests added after a failing case stay. The suite's size was counted so the item states its scale. It follows `artifact-types/registry.md` § Backlog Item.

## Consequences

Nothing changes in the tests. The item is reopened on request.
