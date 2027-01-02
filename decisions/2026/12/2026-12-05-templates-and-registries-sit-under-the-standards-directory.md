---
decision_uuid: 3cf30094-1be7-4c08-980a-4b55aee061fb
decision_slug: 2026-12-05-templates-and-registries-sit-under-the-standards-directory
title: "Templates and registries are standards, and sit under the standards directory"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-05
concerns: [repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, document_title: "Engines are generated from one scaffold that pins the kernel"}
---

# Templates and registries are standards, and sit under the standards directory

## Challenge Statement

In the engine repositories the scaffold generates, templates and registries are top-level directories beside the standards directory. Templates define what an engine's documents look like, and registries define which values their fields may take, so both govern an engine's work as its standards do. Placed apart from the standards, they read as something other than standards, and a reader or tool looking for everything that governs an engine must look in several trees.

## Decision

- In an engine repository, templates and registries live inside the standards directory, not at the top level.
- The scaffold generates them there, and tools that read them find them there.

## Rationale

Where a file sits tells a reader what it is. Templates and registries are part of an engine's standards: they shape documents and close vocabularies just as guidelines shape work, and they change for the same reasons. Placing them with the standards says so, and keeps everything an engine is governed by in one tree, which is where a person or an agent looks first. The cost is a one-time move in the scaffold and the tools that read these paths, made while there are few engine repositories to migrate.

**When to revisit:** if a tool needs templates or registries outside the standards tree.

## Options Considered

### Under the standards directory (chosen)

Templates and registries sit inside the engine's standards directory.

**Advantages**

- The layout matches what they are: part of the standards.
- One tree holds everything that governs the engine, so it is found in one place.

**Disadvantages**

- The scaffold and the tools that read these paths must change, and existing engines must move the directories.

### At the top level

Templates and registries stay beside the standards directory, as the scaffold writes them today.

**Advantages**

- No change to the scaffold, the tools or existing engines.

**Disadvantages**

- Presents templates and registries as something other than standards.
- What governs the engine is split across several top-level trees.

## Consequences

- The scaffold, `engine-document` and `engine-lint` move to the new paths; the kernel's own layout follows when its standards directory is settled.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
