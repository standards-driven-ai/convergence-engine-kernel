---
backlog_item_uuid: e3b81396-a8a3-497d-913c-047db8e01b0a
backlog_item_slug: hidden-choice-reviews-only-unsigned-files
title: "The hidden-choice guardrail reviews only the files of a Change that need no signature"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Before a Change that mixes signed and unsigned paths is first reviewed, or at the guardrail's first value check-in"
concerns: [guardrails, change-control]
cites_guardrails:
  - {document_kind: guardrail, document_uuid: 858a7878-9979-4474-927f-dd6ae620d901, document_title: "Hidden Choice"}
cites_decisions:
  - {document_kind: decision, document_uuid: 6c5a68c0-c7a3-44f6-9652-26ce39427a7d, document_title: "A guardrail may run only where nobody signs each Change"}
---

# The hidden-choice guardrail reviews only the files of a Change that need no signature

## What

`guardrail:hidden-choice` is marked `unsigned_changes_only`, and whether a signature is needed is resolved per file from `change_signer` (`decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned`). Yet when it runs, it still reviews the whole Change: every changed file, including those whose own setting requires a person's signature.

## Why It Matters

Files a person must sign are seen by that person, so asking the guardrail about them spends tokens and time on choices a signer will see anyway, and can raise findings on them that block an otherwise unsigned Change. The per-file resolution exists so that only files nobody sees are reviewed this way.

## Context to Resume

Found during: The transition audit, 2026-12-08.

- The mechanism is `src/convergence_engine_kernel/review/hybrid/hidden_choice.py`, one closed question per changed file; selection is in `src/convergence_engine_kernel/review/selection.py`.
- The guardrail's Checklist (§ When it runs) and the Decision describe which Changes it runs on, not which files of a Change it reads; whichever is built, both should say.
- `backlog:hidden-choice-value-check-ins` measures whether it adds value; narrowing what it reads changes its cost, so record the change at the next check-in.

## Intended Shape

The guardrail reads only the files of a Change whose resolved `change_signer` is `none`; a signed file is listed as not applicable for that reason. Tests: a Change mixing signed and unsigned files sends questions only for the unsigned ones, and a fully signed Change sends none.
