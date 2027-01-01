---
change_uuid: 01a2a58e-00af-750f-865a-0b072aea39e3
change_slug: backlog-records-a-vocabulary-for-found-during-activities
title: "The backlog records a closed vocabulary for the activity that found an item"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [vocabulary]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
covers_documents: [{document_uuid: 2f7497cf-f811-40a1-b35b-f0835a648256, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "Backlog Item", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The backlog records a closed vocabulary for the activity that found an item

## Change

The backlog gains an item for a closed vocabulary of the activities that a backlog item's "Found during: …" note describes, so that how an item was found can be read by a tool rather than only by a person.

## Rationale

The maintainer ruled that this vocabulary be recorded as a backlog item. The step `records-name-what-made-them` (`decision:2026-12-22-a-document-names-what-made-it`) moves an old backlog item's `discovered_by` text into § Context to Resume as "Found during: …", free text no tool can group. The item has a Change of its own rather than sharing `change:backlog-records-checking-kernel-migrations-before-merge`, the other backlog item this request adds, because a Change records one change to one thing and the two items concern unrelated subjects. It follows `artifact-types/registry.md` § Backlog Item: a trigger, at least one cited record, and every section filled.

## Consequences

Nothing changes in the tools. The item is reopened by its trigger, or on request.
