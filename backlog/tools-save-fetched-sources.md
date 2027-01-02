---
backlog_item_uuid: 9aa99720-e3d1-4d45-8ff9-c62d0356feae
backlog_item_slug: tools-save-fetched-sources
title: "Tools that fetch outside material save it as a source document"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A source record kind is declared in the kernel, or a kernel tool first fetches material that a record will cite"
concerns: [sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: 265e38b6-4662-48c6-94b9-e971e5246be7, document_title: "Engines beyond those installed are found through one generated catalog per list"}
---

# Tools that fetch outside material save it as a source document

## What

The kernel's tools that read outside material keep only derived data, never the fetched bytes as a source a document can cite. `engine-catalog fetch` and `refresh` parse a published catalog and keep rows in the machine's SQLite cache; `engine-catalog generate` and `read-engine` read an engine's files from git and keep its manifest; `engine-module` fetches standard modules into a cache pinned by commit and digest. None writes a source document, and the kernel declares no source document kind to write.

## Why It Matters

A statement drawn from fetched material is cited to its owning source with the date read. Where the fetched bytes are kept, a later reader can confirm what the source said on that day even after it changes or disappears; where only a cache row is kept, that proof is lost once the cache is rebuilt. Today the gap is small: catalogs and manifests are copies of engines' own files at a named commit, and standard module sources are pinned by commit and digest, so git already holds the bytes. A tool that fetches material from a party without version history (a web page, an API response) would leave nothing to cite.

## Context to Resume

Found during: Checking whether kernel tools save what they fetch.

- No kernel tool yet fetches material that a document cites; the fetches above are discovery and loading, each reproducible from a commit.
- Saving the bytes needs a source document kind (its fields, where its files sit, how large files are kept), which is not a few minutes' change: it is a new kind in `document-kinds.yaml` with its template, lint and a writer shared by every fetching tool.

## Intended Shape

- A source document kind holding the fetched bytes (or a content-addressed file beside it), the URL or repository and commit, the time read in UTC and the digest.
- One atomic writer every fetching tool calls after a successful fetch, so a document can cite the source by reference object; `engine-catalog fetch` is the first caller.
