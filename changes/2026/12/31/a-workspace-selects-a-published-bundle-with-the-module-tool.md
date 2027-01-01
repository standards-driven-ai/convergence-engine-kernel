---
change_uuid: 01a2cb79-f4cb-7230-8872-3a8951102f27
change_slug: a-workspace-selects-a-published-bundle-with-the-module-tool
title: "A workspace selects a published bundle by slug with engine-module add-bundle"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [standard-modules]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: cdefeb89-e7d1-4e76-a66a-81fec0ab0a77, effect: added}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v1+237837}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A workspace selects a published bundle by slug with engine-module add-bundle

## Change

Adds the draft Decision `decision:2026-12-31-a-workspace-selects-a-published-bundle-by-slug-with-the-module-tool` and builds it:

- **The command.** `engine-module add-bundle BUNDLE --rev R --source S [--url U] [--project DIR]` (`modules.operations.add_bundle`) finds the bundle by its directory's name at the rev, fills in its UUID, adds it and its source to the selection, and closes and locks once.
- **One finder.** `modules.resolution.find_bundle` holds the finding, parsing and standing checks `resolve_bundle` made inline; `resolve_bundle` keeps the UUID check against the selection. `add_modules` and `add_bundle` share `_with_source`, the source checks `add_modules` made inline.

Tests: a bundle selected by slug with its UUID, source and lock; the rev choosing the bundle's text, a refused lock writing nothing; a project selecting one with the root's source; the command; a new source without a URL, a disallowed URL and a malformed rev refused before anything is written; a bundle already selected; and one the source does not publish.

## Rationale

The request asked for kernel support for selecting a bundle the standards repository publishes, after checking what exists. Resolution of a selected bundle and an engine's default bundle existed; selecting one by hand did not, so the command adds that act and reuses the resolution's finder. Writing Records § Decisions was applied: one ruling, in the directive form, with its revisit.

## Consequences

- Selecting a bundle no longer means copying its UUID by hand.
- A bundle's rev is always given, until bundles have release tags.
