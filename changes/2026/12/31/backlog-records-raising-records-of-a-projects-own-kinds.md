---
change_uuid: 01a2cb5f-a134-76ca-a0e7-21d369012373
change_slug: backlog-records-raising-records-of-a-projects-own-kinds
title: "The backlog records raising the records of kinds a project declares"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [change-control]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: d5231f99-c9a5-4e07-9670-86b5a7fb2049, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "Backlog Item", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The backlog records raising the records of kinds a project declares

## Change

The backlog gains `backlog:own-kinds-step-reads-project-kinds`: the step that raises a repository's own records to their kind's version reads only the root's kinds, and should also read the kinds a project declares and raise that project's records of them.

## Rationale

The maintainer ruled that this be recorded as a backlog item, reopened once any repository declares a kind in a project. Today such a kind's records are raised by hand (`guideline:shapes-and-migrations` § Migrating, rule 6), and no repository declares one. It follows `artifact-types/registry.md` § Backlog Item.

## Consequences

Nothing changes in the tools. The item is reopened by its trigger.
