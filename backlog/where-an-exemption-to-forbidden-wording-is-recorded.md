---
backlog_item_uuid: 888bd172-8992-452f-b7d0-5be3f1d9f514
backlog_item_slug: where-an-exemption-to-forbidden-wording-is-recorded
title: "Where an exemption to forbidden wording is recorded"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "A repository needs one output to use a term its forbidden_terms list rules out"
concerns: [guardrails]
cites_decisions:
  - {document_kind: decision, document_uuid: e955fc7d-8a0c-4518-9eb7-0a68a63a5535, document_title: "A ruling becomes a Decision in the repository that owns it, carries the options weighed, and merges with its change"}
---

# Where an exemption to forbidden wording is recorded

## What

A home for permission to use, in one named output, a term the repository's `forbidden_terms` rules out. `forbidden_terms` holds a term and its replacement only.

## Why It Matters

Some rulings forbid wording in general but allow it in one place. Without a home, the exemption is either lost when such a ruling moves into `forbidden_terms` or kept in prose no check reads.

## Context to Resume

Found during: The record-type generalization consideration.

Suggested: an exemption is a waiver, the kernel kind that overrides one lint finding with a reason. The alternative is to drop per-output exemptions and state the reason. Either needs a ruling; `decision:2026-11-25-a-ruling-becomes-a-decision-in-its-owning-repository-and-merges-with-its-change` sends forbidden wording to `forbidden_terms`.

## Intended Shape

A ruling on the home, and `FORBIDDEN_TERM` skipping an exempted output only where that home covers it.
