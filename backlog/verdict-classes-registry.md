---
backlog_item_uuid: 4442763f-12b1-4a1e-bd0e-0461bc0ab7c8
backlog_item_slug: verdict-classes-registry
title: "Register the verdict classes as a closed vocabulary in registries/"
record_schema_version: 5
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
recorded_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {record_kind: agent_definition, record_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, record_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: not-known, attested_in: {record_kind: attestation, record_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, record_title: "What made this repository's earlier records"}}
trigger: "The next change to the review findings' verdict classes, or before an engine declares a guardrail of its own"
concerns: [vocabulary, guardrails]
cites_patterns:
  - {record_kind: pattern, record_uuid: e0ac8f35-7ad8-4b03-8067-49ae1f62913c, record_title: "Review Findings"}
---

# Register the verdict classes as a closed vocabulary in registries/

## What

The four verdict classes a finding carries (`violation`, `escalation`, `pending-approval`, `advisory`) are a closed vocabulary, but no registry in `registries/` holds them. They are defined in `pattern:review-findings` § Verdict Classes and repeated in code: `VERDICT_CLASSES` in `src/convergence_engine_kernel/record_kinds.py` and `VerdictClass` with `VERDICT_ORDER` in `src/convergence_engine_kernel/review/hybrid/findings.py`.

## Why It Matters

Every other closed vocabulary has one home in `registries/`, which lint and the context tool read. With the classes held in a pattern and two code constants, a new class or a renamed one can drift between them, and an engine that declares its own guardrail has no registry to cite.

## Context to Resume

Found during: The transition audit, 2026-12-08.

- `pattern:review-findings` owns what each class means and what it blocks; the registry would hold the values, and the pattern would cite it.
- The two code constants should read the registry, or a test should prove they match it, as other vocabularies do.

## Intended Shape

A registry, `registries/verdict-classes.md`, with one row per class (value, meaning, whether it blocks the pull request), listed in `registries/registry.md`; `pattern:review-findings` citing it; the code constants derived from it or tested against it, with a negative test for an unregistered class.
