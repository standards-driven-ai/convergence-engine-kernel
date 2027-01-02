---
backlog_item_uuid: f6a2890f-8126-4cef-b2d3-bcd6183d2739
backlog_item_slug: files-go-to-the-home-their-kind-fits
title: "Every file goes to the home whose stated definition fits its kind"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-03
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The next file found in a home whose definition does not fit it"
concerns: [repository-structure, guardrails, session-conduct]
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# Every file goes to the home whose stated definition fits its kind

## What

A rule and a check. Each top-level folder of a repository (engine, kernel, standards or workspace) states what it holds. A session placing a file puts it in the home whose stated definition fits the file's kind. When no home fits, the session either creates one, with its definition and a row in the repository's README contents table, or asks; it never uses the nearest misfit. A check compares each top-level folder with its stated definition and flags folders that have none, and files whose kind the definition does not admit.

## Why It Matters

On 2026-12-03 a group workspace was found holding a research report as a source. The workspace defines `sources/` as raw material as received; the report was research the project had learned, and the workspace had no home for that. The session filed it in the nearest folder instead of creating one or asking, and nobody expects research inside a source's description, so it was effectively buried. Nothing stated the rule, and nothing compared a file with its folder's definition.

## Context to Resume

Found during: A review of a group workspace on 2026-12-03, which found a research report filed as a source.

- The misfiled report has since moved to the workspace's new `knowledge/` home, with its identifier kept.
- Document kinds already declare their homes (`document-kinds.yaml`, `homes:` on each kind), and lint already flags Markdown content outside every kind's home (`CONTENT_OUTSIDE_KINDS`, `decision:2026-12-06-content-uses-the-registered-document-kinds`) and a governed file at no kind's home (`UNRECOGNIZED_DOCUMENT`). What neither covers is a non-document file in a folder that does not fit it. Folders that hold files which are not documents (working papers, sources, published pointers in a workspace) state their definition only in prose, in the README contents table; the check needs that definition as data.
- Where the rule is stated: the session's start or intake (before a file is written) and `guideline:repository-routing`, which today places a change in a repository but not a file in a folder.
- Open: whether a definition is a list of admitted kinds, a closed vocabulary per folder, or a model-run guardrail (closed question) for files that are not documents; and whether creating a home needs the owner's approval in a workspace.

## Intended Shape

1. A rule in the kernel: every file goes to the home whose stated definition fits; when none fits, create the home with its definition and README row, or ask; never the nearest misfit.
2. Each top-level folder's definition stated as data (or derived from the document kinds that name it as a home).
3. A rule-based check in `engine-lint` that flags a top-level folder with no stated definition and a document outside its kind's homes, and a closed-question guardrail, opt-in, for files that are not documents.
