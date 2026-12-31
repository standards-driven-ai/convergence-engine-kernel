---
backlog_item_uuid: 9cbb84e5-4b36-483d-9a0a-0d1146e7d6ed
backlog_item_slug: workspace-references-implementation-repositories
title: "A workspace references the repository that holds its implemented code"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-03
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A workspace's project is first implemented by an engine"
concerns: [repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: 10852014-be03-46ea-a24b-6b36679cad0d, document_title: "A document may reference a document in another workspace"}
---

# A workspace references the repository that holds its implemented code

## What

Implemented code is not checked into a workspace. The workspace holds a reference to the repository (or a directory in a monorepo) that holds it, from which both the remote and the local copy can be found, possibly as a multipart reference. The local path is a per-machine override, kept out of every commit.

## Why It Matters

Engines working from a workspace need to find the code they change, on any machine, without committing one person's local path.

## Context to Resume

Found during: Planning, 2026-12-03.

- The workspace holds a reference to the repository for the implemented code, or to a directory within it for a monorepo, from which both the remote and the local copy are easy to find.

## Intended Shape

- **The committed part** is in the project document, once one exists: for each implementation repository, its remote and an optional directory for a monorepo.
- **The local path** is in the workspace repository's shared git directory (its `config`, as git keeps a submodule's local address), so it is read from every worktree, survives `git clean -fdx` and never shows in `git status`. A git-ignored file in the checkout would be missing from every new worktree.
- **The default,** when nothing is set, is a sibling directory named for the repository, found from the shared git directory so that it also resolves from a worktree.
- **A citation into implementation code** is that repository, the path and the commit (`guideline:versioning` § Citations).
