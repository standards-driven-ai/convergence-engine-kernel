---
change_uuid: 01a2cc72-4fbc-7389-b105-fe1935bb0130
change_slug: backlog-asks-a-bundles-release-tag-form
title: "The curated-compositions backlog item asks a bundle's release-tag form"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [standard-modules]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: 07f8b66f-fcf7-4f50-bdff-f74b8adef425, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: registry, document_uuid: c9b2d606-3378-4e04-9f80-bdc87e7beeef, document_title: "Document Kinds and the Document Header", section: "Backlog Item", version: v9+0291ef}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# The curated-compositions backlog item asks a bundle's release-tag form

## Change

`backlog:curated-compositions-of-standard-modules` gains, in its Context to Resume, the open question of a bundle's release-tag form: a selection pins a bundle by any tag or a full commit, where a standard module's pin must be its own release tag; the release-tag form of `guideline:versioning` § Release Tags would make a bundle's `{bundle_slug}-{MAJOR.MINOR.PATCH}`; and what is left to settle is whether a bundle or composition is released with a version, whether the module tools then refuse another tag as its pin, and how its version moves when a member's pin moves.

## Rationale

The request ruled that the bundle release-tag form question be added to this backlog item, beside the composition's own release version it already asks about. The bundle's current pin rule was read from `modules.selection`, which checks only that a bundle's `rev` is a tag or a full commit. It follows `artifact-types/registry.md` § Backlog Item.

## Consequences

Nothing changes in the tools; a bundle is still pinned by any tag or a full commit until the item is built.
