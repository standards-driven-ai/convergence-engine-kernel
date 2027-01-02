---
backlog_item_uuid: 73c02da3-da8d-4cbb-8513-975e6456ea71
backlog_item_slug: kernel-per-value-tables-to-registries
title: "The kernel's per-value tables move to registries"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "the next change to guideline:harness-support, guideline:model-pinning or guideline:stop-guard"
concerns: [vocabulary, documentation]
cites_decisions:
  - {document_kind: decision, document_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97, document_title: "A document's kind is chosen by a stated test, and a checklist is a kind of its own"}
---

# The kernel's per-value tables move to registries

## What

Tables in the kernel's own guidelines whose first column is a closed set of values, each with its own data, which `guideline:writing-documents` § Choosing a Document's Kind, rule 6, puts in registries:

- `guideline:harness-support`, the table of support statuses (`supported`, `partial`, `unsupported`, `unverified`): a vocabulary with no registry; unique.
- `guideline:model-pinning` § The Kernel's Defaults (Grade, then a model per harness): its values are exactly `registry:capability-grades`; the models per harness are per-value data that registry lacks.
- `guideline:consideration` § Roles and Grades (Lead, Critic, Runner, Runner on a named grade, Subject): unique; a different set from `registry:roles`.
- Harnesses appear as rows or columns of four tables (`guideline:harness-support` § Matrix, `guideline:stop-guard` § Installing, `guideline:model-pinning`, `guideline:harness-support` § Agent and Skill Definitions) with no registry of harnesses.
- `guideline:repository-routing` § Where a Change Belongs (repository kinds, what each owns and never holds): borderline; it is read to route a change, so it may stay as a decision table.

## Why It Matters

A vocabulary tabled in a guideline is not checked as a vocabulary, and the grades table repeats a registry's values, which can drift apart from it.

## Context to Resume

Found during: an audit of per-value tables in six repositories.

The rule: `decision:2026-12-09-document-kinds-are-chosen-by-a-stated-test`. Found by an audit of every per-value table in the kernel, the standards repository and four engines, which found no kernel registry these tables duplicate except `registry:capability-grades`.

## Intended Shape

A registry of harness support statuses (`registries/harness-support-statuses.md`) and one of harnesses (`registries/harnesses.md`), cited by the guidelines; the models per harness as columns of `registry:capability-grades`, or a cited registry keyed by its values, with `guideline:model-pinning` keeping how to choose; the roles table either a registry or, if only the consideration guideline reads it, left with a line saying why.
