---
backlog_item_uuid: ee21bd8d-d06c-486c-9e8d-2fa0ed87a464
backlog_item_slug: sign-off-by-file-pattern
title: "Sign-off required by file-name pattern"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-07
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A group needs sign-off on some file types within a subtree and not others, such as Decisions and policies but not notes, that directories alone cannot separate"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 35b870ed-c707-4535-a884-868858a11cd1, document_title: "Configuration cascades by directory, the deepest file deciding"}
  - {document_kind: decision, document_uuid: 6c5a68c0-c7a3-44f6-9652-26ce39427a7d, document_title: "A guardrail may run only where nobody signs each Change"}
---

# Sign-off required by file-name pattern

## What

`change_signer` resolves by directory only (`decision:2026-12-07-configuration-cascades-by-directory`), so a subtree requires a signature for every file in it or for none. A group cannot require sign-off for one kind of file, such as Decisions, guidelines or policies, while letting other files beside them, such as notes or logs, merge on the guardrail's pass.

## Why It Matters

Sections rarely hold one kind of file. Without patterns a group either signs the notes beside its policies, spending a member's time where nothing needs it, or moves files into directories shaped by sign-off rather than by their subject. Known gap meanwhile: a group separates such files by directory, or signs the whole subtree.

## Context to Resume

Found during: Rulings on per-Change signatures and cascading configuration.

The resolver is `src/convergence_engine_kernel/configuration_cascade.py`; `review/sign_off.py` resolves each path by its own setting, and a Change needs a signature only for the paths whose setting requires one. Pattern syntax should follow `surfaces` in `.engine-review.yaml` (`review/surfaces.py`: `dir/**`, a slash-less glob for a root file), so a reader learns one syntax.

## Intended Shape

Defined target: a cascading key in `.engine-review.yaml`, valid at the root and in any subdirectory's file, such as `change_signer_by_pattern: [{paths: ["*.md", "policies/**"], signer: person}]`, its globs relative to the file's own directory. For each changed path the deepest file wins as today; within one file the first matching pattern decides, and a path no pattern matches takes the file's `change_signer`. Each path still takes its own setting. Described under both `.engine-review.yaml` headings in `registry:configuration-keys`, tested positive and negative per pattern, nested, and across a mixed Change.
