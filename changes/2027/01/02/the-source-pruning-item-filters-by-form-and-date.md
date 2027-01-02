---
change_uuid: 01a2d4af-7df2-733b-9aeb-6f3645a5b749
change_slug: the-source-pruning-item-filters-by-form-and-date
title: "The source-pruning item filters by form and date, not by subject"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [sourcing]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: cac541f0-f451-4568-a732-00d0f665daaf, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-02, stated_at: "2027-01-02T09:25:37.190000Z"}
---

# The source-pruning item filters by form and date, not by subject

## Change

`backlog:prune-sources` no longer filters by subject: its title, What, Why It Matters and Intended Shape name a form and a date only, and its Context to Resume keeps the original idea and says why the subject filter was dropped. It was retitled with `engine-document retitle`.

## Rationale

A source names no document it bears on (`decision:2027-01-02-a-source-names-no-document-it-bears-on`), so a tool that pruned sources by the documents they are about would have no field to read. The maintainer ruled that the filter be removed rather than rebuilt on the documents that cite a source.

## Consequences

The pruning tool, when built, selects sources by form and date alone.
