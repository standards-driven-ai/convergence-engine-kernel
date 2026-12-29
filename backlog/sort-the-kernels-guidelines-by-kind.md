---
backlog_item_uuid: 1c7b19e2-ec67-480c-913c-8996a464f41e
backlog_item_slug: sort-the-kernels-guidelines-by-kind
title: "The kernel's own guidelines are sorted by the kind table"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-09
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, record_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "the kernel's per-value tables move to registries (backlog:kernel-per-value-tables-to-registries), or a kernel guideline is next split"
concerns: [documentation]
cites_decisions:
  - {record_kind: decision, record_uuid: 81be8ce0-7e12-4166-834d-e043ef18eb97, record_title: "A record's kind is chosen by a stated test, and a checklist is a kind of its own"}
---

# The kernel's own guidelines are sorted by the kind table

## What

The kernel's own guidelines have not been read against every row of `guideline:writing-records` § Choosing a Record's Kind. Step lists that carry no weighing may be `repeatable-procedure` patterns (`guideline:consideration` § The Steps, whose guideline `procedure:consideration` names in `governed_by`, is the first to read, though some of its steps weigh); lists of checks asked at one point may be checklists; choices settled by conditions may want the decision-table form. The per-value tables are a separate item (`backlog:kernel-per-value-tables-to-registries`).

## Why It Matters

The kernel's guidelines are what every engine reads first and copies the form of; if they keep applied content inside guidance, the engines' splits have no example to follow.

## Context to Resume

Found during: the review of the record-kind boundaries.

The kind table and its rules: `decision:2026-12-09-record-kinds-are-chosen-by-a-stated-test`. The earlier sort of the kernel's guidelines into guidelines and patterns: `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice` § Decision, item 5.

## Intended Shape

Each kernel guideline read section by section against the table; each section that meets another row moved to a record of that kind and cited; a guideline left with no judgement superseded by the records it split into; the tools that read a moved section read it from its new home.
