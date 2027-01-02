---
change_uuid: 01a2cb5e-6851-7202-97e6-6e02c6d96e49
change_slug: backlog-records-an-interconnection-map
title: "The backlog records a map of how public material, repositories, experiments and measurements connect"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [repository-structure]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 136333e2-d2aa-4aa8-ae83-4e62a6098f55, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "Backlog Item", version: v1+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The backlog records a map of how public material, repositories, experiments and measurements connect

## Change

The backlog gains `backlog:interconnection-map`: something at the centre that knows how public material, the repositories, experiments and measurements connect over time, so that a change to one part names the others that must change, solved generally with engines so any group can use it.

## Rationale

The maintainer ruled that a central map of interconnections be recorded as a backlog item, solved generally. The context tool already answers what a change reaches within one repository, so the item names that as its starting point and what it leaves out. It follows `artifact-types/registry.md` § Backlog Item.

## Consequences

Nothing changes in the tools. The item is reopened by its trigger, or on request.
