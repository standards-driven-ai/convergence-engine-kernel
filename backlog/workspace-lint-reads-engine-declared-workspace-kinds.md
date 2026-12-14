---
backlog_item_uuid: ac89bd53-09e0-4b6f-80ce-0c7109f469ca
backlog_item_slug: workspace-lint-reads-engine-declared-workspace-kinds
title: "Workspace lint reads the kinds engines declare for workspaces"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-14
discovered_by: "the fix letting engine-record new create an engine's workspace-held kind in a workspace"
trigger: "a workspace lints records of a kind an engine declares for workspaces, such as Writing's brief"
concerns: [repository-structure]
related_records:
  - {record_kind: decision, record_uuid: 4efde055-a859-4d71-87ca-e6e45f574393, record_title: "Engines and standard modules extend the record kinds by declaration, and one engine-lint loads their checks"}
---

# Workspace lint reads the kinds engines declare for workspaces

## What

`engine-record new` now writes, at a workspace given as `--root`, a kind the engine it runs from declares for workspaces (`repository: workspace` or `group`), from that engine's template (`guideline:record-kind-standard`, rule 6). Lint run in the workspace does not read that engine's declaration: it reads only the kernel's kinds, the selected standard modules' and the workspace's own, so such a record is not recognized there.

## Why It Matters

A record the tool wrote cleanly is not checked where it lives: its header, fields and sections go unchecked in the workspace, and in a governed directory it is reported as unrecognized, or as content outside the registered kinds.

## Context to Resume

Found writing the first Writing-engine briefs into a group workspace, whose `record-kinds.yaml` declares `brief` with `repository: workspace`. Open: how a workspace names the engines whose workspace-held kinds are in force there. Options: the engines entry of `selected-modules.yaml`, which today carries only slot requirements; a list in the workspace's `.engine-lint.yaml`; or the machine's workspace directory read in reverse. The engine's declaration must be read at a pinned commit, not a working tree, so lint stays reproducible.

## Intended Shape

A workspace names the engines whose workspace-held kinds are in force there, pinned; lint and `engine-record new` read those kinds from it, so the record is created and checked under one declaration, with a negative test for a kind the workspace has not taken in.
