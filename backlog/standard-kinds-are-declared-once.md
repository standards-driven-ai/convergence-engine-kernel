---
backlog_item_uuid: a2e12579-cb6c-4d1e-878a-6ea61e3b6202
backlog_item_slug: standard-kinds-are-declared-once
title: "Which kinds are standards is declared once, in the kind declarations"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-09
discovered_by: "the review of the record-kind boundaries"
trigger: "a standard module or an engine declares a kind of standard, or a fifth list of standard kinds is needed"
concerns: [repository-structure]
related_records:
  - {record_kind: decision, record_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97, record_title: "A record's kind is chosen by a stated test, and a checklist is a kind of its own"}
---

# Which kinds are standards is declared once, in the kind declarations

## What

Which kinds are standards is listed in five places in the code, and they differ: `STANDARD_KINDS` (`src/convergence_engine_kernel/lint/repository_checks.py`), `DECISION_GOVERNED_STANDARD_KINDS` (`src/convergence_engine_kernel/lint/checks.py`, the standard kinds whose `governed_by` names only Decisions, which leaves out `checklist`), `STANDARD_DIRECTORIES` (`src/convergence_engine_kernel/discovery/manifest.py`), `STANDARD_HOMES` (`src/convergence_engine_kernel/measures/sources.py`) and `GOVERNING_KINDS` (`src/convergence_engine_kernel/context_retrieval/relations.py`). `STANDARD_DIRECTORIES` also copies each kind's directory and slug field, and `STANDARD_HOMES` each kind's directory and index; `record-kinds.yaml` already declares each kind's home and slug field, and the index path follows from the registry kind's home; `GOVERNING_KINDS` is the wider set of governing kinds, the standard kinds among them.

## Why It Matters

Adding the checklist kind meant editing all four. A kind of standard a standard module or an engine declares is seen by none of them, so lint does not ask it for a backing Decision, the catalog does not list it and the measures do not count it.

## Context to Resume

Found reviewing `decision:2026-12-09-record-kinds-are-chosen-by-a-stated-test`. The kinds are read as data by `record_kinds.kernel_kinds()` and the context tool's catalog already.

## Intended Shape

A declared attribute on each kind in `record-kinds.yaml` (for example `standard: true`), checked by `EXTENSION_DECLARATION`; `STANDARD_KINDS`, `DECISION_GOVERNED_STANDARD_KINDS`, `STANDARD_DIRECTORIES` and `STANDARD_HOMES` derived from the kinds in force, with each kind's directory and slug field read from its declaration, and `GOVERNING_KINDS` taking its standard kinds from the attribute and keeping its other governing kinds; `guideline:record-kind-standard` and `artifact-types/registry.md` saying which kinds are standards by that attribute.
