---
backlog_item_uuid: 3da42025-4b58-4100-b6a5-3540106c5562
backlog_item_slug: kernel-pin-update
title: "Moving an engine to a newer kernel commit"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first kernel change an existing engine needs"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 1edf21d6-2e14-48eb-804a-0cd3cc0d85e1, document_title: "A dependent pull request may pin an unmerged kernel commit"}
  - {document_kind: decision, document_uuid: c6f8e395-3bac-4a87-901a-15e11225bbd6, document_title: "Engines are generated from one scaffold that pins the kernel"}
---

# Moving an engine to a newer kernel commit

## What

A way to move an engine's kernel pin forward: update the commit in `pyproject.toml`, relock, refresh the copied document templates, and show what changed.

## Why It Matters

An engine receives kernel changes only when its pin moves. Without a defined path, pins drift apart and the copied templates go stale.

## Context to Resume

Found during: The kernel's early planning.

The scaffold copies the kernel's document templates into each engine (`templates/documents/`) for reading; `engine-document` renders from the pinned kernel's own templates, so a stale copy misleads a reader but not the tool. A pin-update process, planned in a private working paper, is the intended home. Until the kernel publishes releases, a pin may move to an unmerged kernel commit only under `decision:2026-11-25-a-dependent-pull-request-may-pin-an-unmerged-kernel-commit`.

## Intended Shape

An `engine-scaffold` subcommand, or a step in the pin-update process, that rewrites only kernel-owned files and refuses to touch anything an engine has changed. It runs `engine-migrate` after moving the pin, in the same pull request, as one Change marked as a correction (`guideline:shapes-and-migrations` § Migrating).
