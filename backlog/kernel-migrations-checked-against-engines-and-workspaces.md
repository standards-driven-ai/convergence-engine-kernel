---
backlog_item_uuid: 5acf0442-39eb-4ae0-8991-115702c2e140
backlog_item_slug: kernel-migrations-checked-against-engines-and-workspaces
title: "A kernel migration is checked against the engines and workspaces before the kernel change merges"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-22
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A kernel migration step breaks or misses a header shape in an engine or workspace after its pin moves, or the number of repositories pinning the kernel makes a broken pin move costly"
concerns: [change-control]
cites_guidelines:
  - {document_kind: guideline, document_uuid: 6f6ab766-b4da-4c8c-b135-b3cf5ea357e8, document_title: "Shapes and Migrations"}
---

# A kernel migration is checked against the engines and workspaces before the kernel change merges

## What

A kernel change that adds or alters a migration step is tested only against the kernel's own documents and the step's fixtures. Nothing runs it against the engines and workspaces that pin the kernel before the kernel change merges, so a header shape the step mishandles is found only when a repository moves its pin.

## Why It Matters

A step that misreads a shape found only elsewhere fails, or rewrites a document wrongly, at that repository's pin move, after the kernel change has merged. The value of checking earlier is limited: every pin move already runs `task migrate -- --check` and lint, so nothing wrong reaches a default branch unseen; an earlier check only moves the discovery before the kernel merge.

## Context to Resume

Found during: Review of the empty-fields migration's reach.

- `guideline:shapes-and-migrations` § Migrating says a pin move runs the chain; it says nothing about checking a step against other repositories before release.
- The cost of running every step against every repository grows with each engine and workspace that pins the kernel.
- The person working on a kernel change can reach only the official repositories and their own workspaces, never another person's, so a full check is impossible by construction.
- The empty-fields step (`leave-out-empty-fields`) was checked by hand against the local clones of the official repositories, which held no Change records and no empty fields.

## Intended Shape

A sub-linear check, run before a kernel change that adds or alters a migration step merges. For example: gather each distinct header shape (each kind's set of keys and value forms) from the repositories the person can reach, without their content, and run the chain once per distinct shape rather than once per document or repository; or sample a fixed number of documents per kind. Its result is recorded on the kernel change. A repository the person cannot reach is left to its own pin move.
