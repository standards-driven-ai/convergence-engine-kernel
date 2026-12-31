---
backlog_item_uuid: f600ba84-40b5-48b3-bde4-599bfb5e7078
backlog_item_slug: mutation-testing-before-launch
title: "Mutation testing deferred to the end, run on every repository before launch"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [debt]
discovered_on: 2026-12-06
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The foundation and engine code settles, before launch"
concerns: [guardrails, efficiency]
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: c4d9d6eb-850a-4ff7-9365-a50bafc2af6d, document_title: "Semantic versioning for the kernel"}
---

# Mutation testing deferred to the end, run on every repository before launch

## What

Mutation testing is held until the end of the foundation and engine work, then run on every repository whose code has never had a mutation run, before launch. Pending today (read 2026-12-06):

| Repository | Code | State |
| --- | --- | --- |
| `convergence-engine-kernel` | `src/`: `engine-lint`, `engine-document`, `engine-review`, `engine-procedure`, `engine-stop-guard`, `engine-context-retrieval` | no mutation task and no coverage measure in `Taskfile.yml` |
| `convergence-engine-standards` | the use-case checks tool, `modules/result-kind/use-case/checks/` | never run: `mutmut` needs `libcst` built from source on Intel macOS, which needs a Rust toolchain (its `backlog/load-use-case-checks-in-engine-lint.md`) |
| steward and the software engines | none yet | each gets a run once it has code |

## Why It Matters

Mutation testing is held until the end: one round with 37K mutants took several days to process on a single workstation. This item keeps it from being lost track of.

Mutation testing judges whether the tests would notice a fault, which coverage cannot show. Running it while the code still changes daily would spend days of machine time on code that is about to change.

## Context to Resume

Found during: Planning, 2026-12-06.

- How mutation results are treated: the testing guidance treats mutation testing as a measure of test quality, not a pass or fail gate; survivors are addressed or listed with a pragma (Software Implementation's testing guideline holds the ruling of 2026-11-28).
- The Rust toolchain is an install; the 14-day minimum release age applies to it and to `libcst`.

## Intended Shape

A `test-mutations` task in each repository with code, run once the code settles, with every surviving mutant fixed or listed as an acceptable survivor. The table above is updated as repositories gain code, and the item closes when every row has a completed run.
