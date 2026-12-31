---
backlog_item_uuid: a2e12579-cb6c-4d1e-878a-6ea61e3b6202
backlog_item_slug: standard-kinds-are-declared-once
title: "Which kinds are standards is declared once, in the kind declarations"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "a standard module or an engine declares a kind of standard, or a fifth list of standard kinds is needed"
concerns: [repository-structure]
cites_decisions:
  - {document_kind: decision, document_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97, document_title: "A document's kind is chosen by a stated test, and a checklist is a kind of its own"}
---

# Which kinds are standards is declared once, in the kind declarations

## What

Which kinds are standards is listed in four places in the code, and they differ: `STANDARD_KINDS` (`src/convergence_engine_kernel/lint/repository_checks.py`), `STANDARD_DIRECTORIES` (`src/convergence_engine_kernel/discovery/manifest.py`), `STANDARD_HOMES` (`src/convergence_engine_kernel/measures/sources.py`) and `GOVERNING_KINDS` (`src/convergence_engine_kernel/context_retrieval/relations.py`). `STANDARD_DIRECTORIES` also copies each kind's directory and slug field, and `STANDARD_HOMES` each kind's directory and index; `document-kinds.yaml` already declares each kind's home and slug field, and the index path follows from the registry kind's home; `GOVERNING_KINDS` is the wider set of governing kinds, the standard kinds among them.

## Why It Matters

Adding the checklist kind meant editing all four. A kind of standard a standard module or an engine declares is seen by none of them, so lint does not ask it for a backing Decision, the catalog does not list it and the measures do not count it.

## Context to Resume

Found during: the review of the document-kind boundaries.

Found reviewing `decision:2026-12-09-document-kinds-are-chosen-by-a-stated-test`. The kinds are read as data by `document_kinds.kernel_kinds()` and the context tool's catalog already.

## Intended Shape

A declared attribute on each kind in `document-kinds.yaml` (for example `standard: true`), checked by `EXTENSION_DECLARATION`; `STANDARD_KINDS`, `STANDARD_DIRECTORIES` and `STANDARD_HOMES` derived from the kinds in force, with each kind's directory and slug field read from its declaration, and `GOVERNING_KINDS` taking its standard kinds from the attribute and keeping its other governing kinds; `guideline:document-kind-standard` and `artifact-types/registry.md` saying which kinds are standards by that attribute.
