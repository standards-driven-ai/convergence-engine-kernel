---
backlog_item_uuid: d368adb3-08a3-4c60-9f91-1db1ea8edc78
backlog_item_slug: retired-documents-outlive-a-history-reset
title: "Retired documents that outlive a history reset or a shallow clone"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A repository's history is reset or squashed again, or lint runs in a shallow clone (CI with a fetch depth) and reports a retired record as unresolved"
concerns: [guardrails, decision-records]
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# Retired documents that outlive a history reset or a shallow clone

## What

A backlog item, registry or other document retired by deleting its file stays citable only while git history holds the deletion (`artifact-types/registry.md` § The Document Header, rule 6, and § Backlog Item). When a repository's history is reset to one commit, every such citation and reference object stops resolving, and `REF_RESOLVES` and `REFERENCE_RESOLVES` fail on documents nobody changed. A shallow clone has the same gap for every deletion older than its depth.

## Why It Matters

The kernel's reset to one foundation commit left 20 failing findings on its default branch; each was repaired by hand, pointing the citation at the document that replaced the retired one or dropping it where it was only history. Any engine or standard module whose history is reset, and any CI job that clones shallowly, meets the same failures, with no warning before the reset.

## Context to Resume

Found during: The lint failures after the kernel's history was reset to one foundation commit.

- Resolution through history is described in `artifact-types/registry.md` § Text in Any File ("A shallow clone resolves only what its history holds"); it says nothing of a reset.
- Options seen so far: (a) a guideline step that runs lint on the reset tree before a reset is pushed, and repoints or drops each reference it reports; (b) a committed list of retired documents (UUID, slug, kind, title, the document that replaced it) that lint reads beside history, written by the tool that retires a document, so resolution no longer needs history at all; (c) CI fetches full history, which covers shallow clones but not a reset.
- Option (b) conflicts with "no committed generated lists" unless the list is a record of retirements rather than a generated index; that needs a ruling.

## Intended Shape

A reset or a shallow clone never turns a retired document's citation into a failure: either the procedure for a reset includes the lint pass and the repair, or retired documents resolve from a source that survives the reset. The guidance names which, and lint's documentation states it.
