---
backlog_item_uuid: 7c9213ce-096e-4ea8-b5c3-e647b54e89c9
backlog_item_slug: templates-and-registries-under-the-standards-directory
title: "Move templates and registries under the standards directory, as ruled"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Before a second engine is generated from the scaffold after launch, or when the kernel's standards directory is settled"
concerns: [repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: 3cf30094-1be7-4c08-980a-4b55aee061fb, document_title: "Templates and registries are standards, and sit under the standards directory"}
---

# Move templates and registries under the standards directory, as ruled

## What

`decision:2026-12-05-templates-and-registries-sit-under-the-standards-directory` rules that, in an engine repository, templates and registries live inside the standards directory, and that the scaffold, `engine-document` and `engine-lint` move to the new paths. They are still at the top level: the scaffold generates `templates/` and `registries/` at the root, and the tools read them there.

## Why It Matters

A ratified Decision is not yet carried out, so every engine generated now takes the old layout and will need moving, and a reader of the Decision finds the repositories contradicting it. The move is cheapest while there are few engine repositories.

## Context to Resume

Found during: The transition audit, 2026-12-08.

- The Decision's Consequences: the kernel's own layout follows when its standards directory is settled.
- Paths to change: the `homes` of the `registry` kind in `document-kinds.yaml` (`registries/{slug}.md`), the scaffold's templates under `templates/engine-repository/`, `engine-document`'s template lookup, lint's reading of registries, and the context tool's index.
- Each existing engine moves once, in its own change, after the kernel release that supports both or only the new paths.

## Intended Shape

The scaffold generates templates and registries under the standards directory; the tools find them there; a test generates an engine and lints it clean; existing engines move in their own changes.
