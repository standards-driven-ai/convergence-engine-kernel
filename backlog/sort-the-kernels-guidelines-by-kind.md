---
backlog_item_uuid: 1c7b19e2-ec67-480c-913c-8996a464f41e
backlog_item_slug: sort-the-kernels-guidelines-by-kind
title: "The kernel's own guidelines are sorted by the kind table"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "the kernel's per-value tables move to registries (backlog:kernel-per-value-tables-to-registries), or a kernel guideline is next split"
concerns: [documentation]
cites_decisions:
  - {document_kind: decision, document_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97, document_title: "A document's kind is chosen by a stated test, and a checklist is a kind of its own"}
---

# The kernel's own guidelines are sorted by the kind table

## What

The kernel's own guidelines have not been read against every row of `guideline:writing-documents` § Choosing a Document's Kind. Step lists that carry no weighing may be `repeatable-procedure` patterns (`guideline:consideration` § The Steps, whose guideline `procedure:consideration` names in `governed_by`, is the first to read, though some of its steps weigh); lists of checks asked at one point may be checklists; choices settled by conditions may want the decision-table form. The per-value tables are a separate item (`backlog:kernel-per-value-tables-to-registries`).

## Why It Matters

The kernel's guidelines are what every engine reads first and copies the form of; if they keep applied content inside guidance, the engines' splits have no example to follow.

## Context to Resume

Found during: the review of the document-kind boundaries.

The kind table and its rules: `decision:2026-12-09-document-kinds-are-chosen-by-a-stated-test`. The earlier sort of the kernel's guidelines into guidelines and patterns: `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice` § Decision, item 5.

## Intended Shape

Each kernel guideline read section by section against the table; each section that meets another row moved to a document of that kind and cited; a guideline left with no judgement superseded by the documents it split into; the tools that read a moved section read it from its new home.
