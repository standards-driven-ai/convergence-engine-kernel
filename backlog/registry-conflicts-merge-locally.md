---
backlog_item_uuid: e0152177-044e-41b9-9fa7-74b87a7187c6
backlog_item_slug: registry-conflicts-merge-locally
title: "Registry tables that merge by union must be merged locally, since GitHub's merge ignores the union driver"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The next pull request that conflicts only in a union-merged table, or before a second member opens pull requests in parallel"
concerns: [change-control, repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release"}
---

# Registry tables that merge by union must be merged locally, since GitHub's merge ignores the union driver

## What

Tables that only gain rows (today `decisions/registry.md`, in the kernel and every scaffolded engine) carry `merge=union` in `.gitattributes`, so two pull requests that each add a row never conflict (`decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages`). GitHub's pull-request merge ignores `merge=union`: tested on 2026-12-08, it reports such a pull request as conflicting. The union driver applies only to a merge run locally with git.

## Why It Matters

The Decision's promise holds only for local merges. On GitHub, the second of two pull requests that each add a registry row shows a conflict and cannot be merged from the pull request page, which stalls parallel work at the planned rate of many merged requests a day.

## Context to Resume

Found during: A test of a pull request merge on GitHub, 2026-12-08.

- Workaround today: merge the base branch into the pull request's branch locally (the union driver resolves the table), run `engine-lint` (`TABLE_ORDER`) and `engine-document sort-tables` if needed, then push, so GitHub sees no conflict.
- `artifact-types/registry.md` and the Decision both state that union merging prevents the conflict, without saying it applies only to local merges; whichever fix is chosen, both should say where the driver runs.
- Options to weigh: a documented local-merge step in the guideline that covers merging; a tool (`engine-document merge-base` or similar) that brings a branch up to date with union applied and re-sorts; a CI job that does the same on a conflicting pull request; or removing the shared table where no required function is lost, as the Decision already prefers for shared lists.

## Intended Shape

The chosen mechanism, stated in the guideline that governs merging, with the Decision's and `artifact-types/registry.md`'s wording corrected to say the union driver runs only in local merges, and a test that two branches each adding a row merge cleanly through it.
