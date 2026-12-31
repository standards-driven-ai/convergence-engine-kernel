---
backlog_item_uuid: ace97afa-f45d-4e4f-8c89-4727904e8ff4
backlog_item_slug: engine-bounds-and-overlap-check
title: "Engines state their bounds in the manifest, and a check catches two engines that overlap"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Before the first release of a published list of engines, or the first steward install of a second engine"
concerns: [repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, document_title: "Engines cite only the kernel and the standards they select, and state their own boundaries"}
---

# Engines state their bounds in the manifest, and a check catches two engines that overlap

## What

The engine identity file (`engine.yaml`) gains `bounds`, which states an engine's boundaries checkably: the document kinds it owns, the result kinds it produces and the action kinds it takes. A check over every engine in one published list fails when two engines' bounds overlap, before that list is released; a steward runs the same check when it installs an engine.

## Why It Matters

`decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` rules both in its Consequences and is ratified, but neither the field nor the check exists. Until they do, two engines can claim the same document kind or result kind, and nothing notices until a workspace selects both and their documents collide.

## Context to Resume

Found during: Reviewing what a ratified Decision's consequences left unbuilt.

- The ruling and why the field is named `bounds`, not `boundaries`: `decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards` § Decision and § Consequences. Its "When to revisit" waits on this design: when `bounds` and the definition of overlap are designed.
- The engine identity file's fields: `artifact-types/registry.md` § Engine Identity, checked by `ENGINE_IDENTITY`.
- Open: what counts as overlap for action kinds; whether a result kind two engines produce is always an overlap or may be shared by declaration.

## Intended Shape

- `bounds: {document_kinds: [...], result_kinds: [...], action_kinds: [...]}` in `engine.yaml`, checked for shape by `ENGINE_IDENTITY`.
- One pure overlap function over several engines' bounds, called by the list's release check and by the steward's install, each refusal naming both engines and the value they share.
