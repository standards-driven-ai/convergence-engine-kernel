---
backlog_item_uuid: 07f8b66f-fcf7-4f50-bdff-f74b8adef425
backlog_item_slug: curated-compositions-of-standard-modules
title: "Curated, tested, versioned compositions of standard modules for a purpose"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A group with no specialist wants a working set of standard modules for a purpose, or two groups assemble the same set by hand"
concerns: [standard-modules]
cites_decisions:
  - {document_kind: decision, document_uuid: 88294f26-be96-4ec4-a03b-4eff6c48851d, document_title: "One term, standard module: the standards package is retired"}
---

# Curated, tested, versioned compositions of standard modules for a purpose

## What

A composition: a curated set of standard modules, with the facet instances selected with them, put together for one purpose (a kind of product, a stack, a line of work), tested together, released with a version, and chosen as a whole by someone who is not a specialist in the discipline. Each standard module in it is fetched once and shared by every composition that holds it. The composition's name gets a naming pass when it is built; "composition" is a working word, not a term.

## Why It Matters

With the standards package retired (`decision:2026-12-28-one-term-standard-module-and-the-standards-package-is-retired`), a group chooses standard modules one by one. A group with no specialist cannot judge which modules belong together or which conflicts between them matter, and every group that wants the same set assembles and tests it again. A composition someone curated and tested lets such a group start from a set known to work, and keeps the variance an engine exists to remove out of the choice of standards.

## Context to Resume

Found during: the request that retired the standards package for the one term standard module.

- A bundle (`artifact-types/registry.md` § Bundles) is already a published selection of standard modules and facet instances, pinned by tag or commit, and a selection may name it; a named stack is a bundle. It carries no version of its own beyond its tag, and nothing tests or curates it. The first question is whether a composition is a bundle with testing, a release version and curation added, or a new thing.
- The module cache already keeps each standard module once, by its pin; a composition that shares modules needs two compositions pinning one module differently to be resolved, as two bundles are today (the lock stops until the selection pins it itself).
- Conflicts among the standards a composition combines: `backlog:conflicts-among-combined-standards`.
- Open: a bundle's release-tag form. A selection pins a bundle by a tag or a full commit, but no tag form is defined for a bundle, and the module tools accept any tag as its `rev`, where a standard module's `rev` must be its own release tag (`artifact-types/registry.md` § Bundles and § Standard Module Selection and Lock). The release-tag form, `{released_slug}-v{MAJOR.MINOR.PATCH}` (`guideline:versioning` § Release Tags), would make it `{bundle_slug}-{MAJOR.MINOR.PATCH}`; to settle: whether a bundle, or a composition, is released with a version at all, whether `engine-module` then refuses another tag as a bundle's `rev`, and how a bundle's version moves when a member's pin moves.
- Open: who curates an official composition, what "tested" means for it (the battery over sample work, the lock check, both), and whether a group may override a composition's members as it overrides a module's standards.

## Intended Shape

1. A composition names its standard modules and facet instances, its purpose in words a non-specialist can choose by, and a release version.
2. Choosing one selects its modules as a whole; each module is fetched once into the cache and shared with any other composition holding it.
3. A composition is released only after its tests pass on its modules together, and its release says what changed in its members.
4. Its name, and the term for it, get a naming pass when it is built.
