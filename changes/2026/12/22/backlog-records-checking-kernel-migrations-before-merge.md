---
change_uuid: 01a29fda-20a0-7461-a9c6-e6ee2721cd9b
change_slug: backlog-records-checking-kernel-migrations-before-merge
title: "The backlog records checking a kernel migration against engines and workspaces before merge"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
covers_documents: [{document_uuid: 5acf0442-39eb-4ae0-8991-115702c2e140, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
conforms_to:
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "Backlog Item", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The backlog records checking a kernel migration against engines and workspaces before merge

## Change

The backlog gains an item for checking a kernel change that adds or alters a migration step against the engines and workspaces that pin the kernel, before the kernel change merges.

## Rationale

The request asked for this item, with the constraints it records: the cost grows with every repository that pins the kernel, a person can reach only the official repositories and their own workspaces, a sub-linear method is wanted (each distinct header shape once), and the value is limited because every pin move already runs `task migrate -- --check`.

## Consequences

Nothing changes in the tools. The item is reopened by its trigger.
