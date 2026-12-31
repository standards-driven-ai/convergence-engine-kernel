---
backlog_item_uuid: 302fb527-d15b-4bb2-8e5c-1c2ba09d2638
backlog_item_slug: rule-based-checks-in-rust
title: "Port the rule-based checks to Rust, run side by side first"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-01
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Rule-based checks become slow enough to matter"
concerns: [guardrails, efficiency]
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Port the rule-based checks to Rust, run side by side first

## What

Port the kernel's rule-based checks from Python to Rust, and run both side by side for a while, comparing their results.

## Why It Matters

Speed, and a second implementation that catches mistakes in either.

## Context to Resume

Found during: Planning, 2026-12-01.

- The checks might move to Rust someday for performance, running side by side with the Python checks for a while as an extra guard against mistakes.
- Every engine has the Python checks: `decision:2026-12-02-guardrails-are-rule-based-closed-question-or-model-run-and-posture-replaces-stance`.
