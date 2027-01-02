---
backlog_item_uuid: d5231f99-c9a5-4e07-9670-86b5a7fb2049
backlog_item_slug: own-kinds-step-reads-project-kinds
title: "The step that raises a repository's own documents also reads the kinds a project declares"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-31
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "any repository declares a record kind in a project's own document-kinds.yaml"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 78bdf12f-930e-4a9e-9b5d-bca2bf6ea734, document_title: "engine-migrate raises the documents of a repository's own kinds to their kind's version"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, document_title: "Shapes and Migrations"}
---

# The step that raises a repository's own documents also reads the kinds a project declares

## What

`engine-migrate`'s last step, `records-of-own-kinds-at-their-kinds-version`, raises each document of a kind the repository declares in its root `document-kinds.yaml` to the version the declaration states. It reads only the root's kinds. It should also read the kinds a project declares in its own `document-kinds.yaml`, and raise that project's documents of them.

## Why It Matters

Today a kind a project declares is raised by hand (`guideline:shapes-and-migrations` § Migrating, rule 6). No repository declares one yet, so nothing is lost now; once one does, each of its documents must be raised and checked by hand at every pin move that reaches the kind, which the step exists to spare.

## Context to Resume

- The step and its rules: `decision:2026-12-28-engine-migrate-raises-a-repositorys-own-documents-with-their-kind`. Its kinds come from `own_kinds` in `src/convergence_engine_kernel/migrations/cli.py`.
- A project is a directory with its own `selected-modules.yaml`; its own kinds apply only inside it (`guideline:finding-context` § What the Tool Reads).
- The step must raise a project's documents only by that project's kinds, never apply them outside it, and refuse a document not in its kind's shape exactly as it does at the root.

## Intended Shape

The step is given each project's kinds beside the root's and raises a document by the kinds in force where it sits; tests cover a project's document raised, a root document left to the root's kinds, and a project kind never applied outside its project.
