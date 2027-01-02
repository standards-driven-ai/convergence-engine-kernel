---
backlog_item_uuid: 41445465-279e-4ca7-9c49-688cf6ed20c1
backlog_item_slug: variant-renderer
title: "The variant renderer and its checks"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first real A/B test"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 9a429bcd-ff4e-4548-aafe-3fc51735f58d, document_title: "Git holds version history; semver is for interfaces and packages, and every v0.x.x is a pre-release"}
---

# The variant renderer and its checks

## What

Build the variant form `guideline:versioning` § Variants settles: the marks for two arms under one variant UUID in a prose document, the variant document, a renderer every reader goes through, and the checks on the merged result.

## Why It Matters

Until it exists, lint, search and the context tool would see both arms of a live variant as one text, and nothing stops blocks crossing after a clean merge.

## Context to Resume

Found during: The versioning consideration's implementation plan.

The form is ruled in `decision:2026-12-03-git-holds-version-history-and-semver-is-for-interfaces-and-packages`. Three rules came from tests: blocks nest or stand apart and never cross (git merged two overlapping variants cleanly into crossing blocks); a variant is not concluded while another live variant sits inside the text it would remove; a Change that edits one arm says so. A citation naming an arm goes out of date when its variant is concluded against that arm, a second staleness rule beside the version index's.

## Intended Shape

A renderer in the kernel that takes a document and an arm and returns plain text, used by `engine-lint`, `engine-context-retrieval` and the version index; a lint check that blocks never cross; the variant document's kind.
