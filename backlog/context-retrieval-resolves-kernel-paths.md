---
backlog_item_uuid: 75c0095b-e7b9-4e98-8397-afa7eaf0a74d
backlog_item_slug: context-retrieval-resolves-kernel-paths
title: "The context tool resolves a kernel path cited from an engine"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The next review or session in an engine that cannot open a kernel path it cites"
concerns: [sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: 9241613d-8b3e-4a41-92e3-679ec4791f24, document_title: "The context tool is built in the kernel now, and every kind of file holding context has a template with metadata"}
---

# The context tool resolves a kernel path cited from an engine

## What

From an engine repository, `engine-context-retrieval` cannot resolve a path into the pinned kernel such as `artifact-types/registry.md § Citing Sources`, though documents cite the kernel that way. It should resolve a kernel path, with or without a section, to the pinned kernel's file exactly as it resolves the engine's own.

## Why It Matters

Several review agents working in engines hit it: a reviewer told to ask the context tool before searching cannot follow a cited kernel standard, so it searches by hand, reads an unpinned copy, or skips the check.

## Context to Resume

Found during: Review agents in engine repositories.

- Where the subject is resolved: `resolve_subject` in `src/convergence_engine_kernel/context_retrieval/relations.py` (a path, a document ID, a former ID, a UUID, or a unique path ending), after the ` § ` section is cut off.
- The pinned kernel is indexed beside the repository's files from the installed package's data (`installed_kernel_data` in `context_retrieval/index.py`); whether its paths are stored relative to that data root, and whether `documents_where` reaches the attached kernel index, is the first thing to establish.
- Why the tool is in the kernel: `decision:2026-12-05-the-context-tool-is-built-in-the-kernel-and-every-context-file-has-metadata`.

## Intended Shape

A kernel path given as a subject (`artifact-types/registry.md`, with or without ` § Section`) resolves to the pinned kernel's file in every command that takes a subject, with a test that runs from an engine-shaped repository with an installed kernel.
