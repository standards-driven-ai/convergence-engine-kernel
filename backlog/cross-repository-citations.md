---
backlog_item_uuid: 4eabb7f9-2091-41db-b47e-a6e84e061b04
backlog_item_slug: cross-repository-citations
title: "Citing a document in another repository, and checking that it resolves"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-11-25
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first record that cites a record in another repository"
concerns: [sourcing]
cites_decisions:
  - {document_kind: decision, document_uuid: 10852014-be03-46ea-a24b-6b36679cad0d, document_title: "A document may reference a document in another workspace"}
  - {document_kind: decision, document_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, document_title: "Engines cite only the kernel and the standards they select, and state their own boundaries"}
---

# Citing a document in another repository, and checking that it resolves

## What

A form for citing a document held in another repository, and a lint check that such a citation resolves. The proposed form, awaiting the maintainer's confirmation, is the one `artifact-types/registry.md` § The Document Header, rule 6, describes: a reference object carrying the document's UUID, with `workspace_uuid` when the document is in another workspace.

## Why It Matters

Slugs are unique within one repository only. Engines cite the pinned kernel and the standards they select, and a result may cite another result by UUID (`decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards`); an unresolved or ambiguous citation misleads silently.

## Context to Resume

Found during: The kernel's early planning.

Within one repository, lint already resolves prose citations (`REF_RESOLVES`) and reference objects (`REFERENCE_RESOLVES`, against this repository and the pinned kernel). A reference object with `workspace_uuid` may name a document elsewhere (`decision:2026-11-26-a-document-may-reference-another-workspace`), but nothing checks that it resolves. For prose across repositories, the identifier could instead name the kernel or standards repository that holds the document (the only repositories whose standards and Decisions an engine cites: `decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards`), or resolve through the context tool. The check needs a way to read the named repositories: the context tool over the repositories the manifests name, or a pinned copy.

## Intended Shape

The confirmed form, then a check that resolves each such citation against the named repositories, and its title and section as `REFERENCE_TITLE` and `SECTION_RESOLVES` do within one.
