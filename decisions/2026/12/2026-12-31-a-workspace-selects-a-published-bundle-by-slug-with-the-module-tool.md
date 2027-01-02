---
decision_uuid: cdefeb89-e7d1-4e76-a66a-81fec0ab0a77
decision_slug: 2026-12-31-a-workspace-selects-a-published-bundle-by-slug-with-the-module-tool
title: "A workspace selects a bundle the standards repository publishes by slug, with the module tool"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [standard-modules]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-31, stated_at: "2026-12-31T23:11:01Z"}
---

# A workspace selects a bundle the standards repository publishes by slug, with the module tool

## Challenge Statement

The standards repository publishes bundles: named selections of standard modules and facet instances, each a `bundle.yaml` in a directory named for its slug (`artifact-types/registry.md` § Bundles). The kernel already resolves a bundle a selection names, confirmed by UUID, and puts an engine's default bundle in force with `engine-module defaults`. A workspace choosing a bundle itself, though, had to write the entry into `selected-modules.yaml` by hand, UUID included, where a standard module is chosen with `engine-module add`.

## Decision

1. **`engine-module add-bundle BUNDLE --rev R --source S [--url U] [--project DIR]` selects a published bundle** at the root or in a project: it finds the bundle by its directory's name at the rev, fills in its UUID from its `bundle.yaml`, adds it to the selection, then closes and locks once, so its standard modules come into force with it.
2. **The rev is given**, a tag or a full commit, as a selection pins a bundle; bundles have no release-tag form for a newest release to be read from.
3. **It refuses before writing anything** where the source is new without a URL or its URL is not an allowed git URL, the rev is not a tag or a commit, the bundle is already selected, the source publishes no bundle by that slug, or the bundle is superseded or retired, and where the lock would fail.

## Rationale

Selecting a bundle is the same act as selecting a standard module, and a hand-written entry carries a UUID copied by hand, which is the kind of copy the tools exist to remove. The resolution that already finds a selected bundle is the one that finds a bundle to add, so the two cannot disagree. A newest-release default would need a bundle release-tag form, which no standard defines.

**When to revisit:** if bundles gain release tags of their own, so `--rev` could default to the newest.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- A workspace selects a bundle in one command, as it does a standard module.
- `resolve_bundle` and the new command share `find_bundle`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
