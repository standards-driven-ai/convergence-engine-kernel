---
backlog_item_uuid: bcd7749b-ec99-4f40-a1a5-345741fb7d57
backlog_item_slug: owned-files-declared-by-the-kernel
title: "The kernel declares owned_files for every kind that owns specialty files"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-09
discovered_by: "The post-merge review battery over kernel #12 (ruling-conformance)"
trigger: "A second kind owns files beside its record, or a home puts several records in one directory"
concerns: [repository-structure, vocabulary]
related_records:
  - {record_kind: decision, record_uuid: f08a4df2-06e9-4fff-9bba-d1827c8c71eb, record_title: "In a workspace, a record owns the files it lists in owned_files"}
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks"}
---

# The kernel declares owned_files for every kind that owns specialty files

## What

The kernel declares the `owned_files` field itself, as a field any record kind may take, so that a record can own specialty files beside it. Today the standards repository's `technical-design` kind declares the field (its standard module `{module_slug: technical-design, module_uuid: c5767379-2e85-435b-a0b2-f6f5c51d4e15}`, `record-kinds.yaml`, read on its default branch 2026-12-09), and kernel lint reads it by name (`src/convergence_engine_kernel/lint/owned_file_checks.py`, `src/convergence_engine_kernel/lint/runner.py`). Several records in one directory may each own specific files there: each lists its own, and a file listed by two records is a finding.

## Why It Matters

Many engines may own specialty files beside their records; technical designs are the first. While the field belongs to one module and the kernel reads it by name, kernel lint gives meaning beyond shape to a field it does not declare, which `decision:2026-11-26-record-kinds-are-extended-by-declaration` leaves to the declaring engine's own checks. `decision:2026-12-09-a-record-owns-the-files-it-lists-in-a-workspace` names a declared ownership property as the better shape once a second kind owns files under another field name. Until then, each new owning kind either reuses the name by convention or cannot own files, and a home with several records in one folder has no rule for which record owns which file.

## Context to Resume

- The rule today: `decision:2026-12-09-a-record-owns-the-files-it-lists-in-a-workspace` (workspaces only; a listed file outside the record's folder is `OWNED_FILE_IN_FOLDER`; a missing one is `REF_RESOLVES`), stated in `artifact-types/registry.md` § Content Uses the Record Kinds.
- That Decision's options weighed a declared ownership property on a field and every file in the record's folder; the folder-wide prototype is recorded in the standards repository's backlog item `{record_kind: backlog_item, record_uuid: a6fc0227-5519-4dd9-b92b-ba008e70064f, record_title: "Have the kernel's lint treat the files in a record's folder as the record's"}`.
- Open: whether the kernel declares `owned_files` on every kind or a kind opts in by declaration, and whether ownership extends beyond workspaces.

## Intended Shape

`owned_files` declared once in the kernel's `record-kinds.yaml`, with its meaning stated in `artifact-types/registry.md`; a kind opts in by its declaration, and lint reads the declaration rather than the field's name. Lint finds a file listed by two records in one directory. A Decision that revises `decision:2026-12-09-a-record-owns-the-files-it-lists-in-a-workspace` records the move; the `technical-design` module drops its own declaration when its kernel pin moves.
