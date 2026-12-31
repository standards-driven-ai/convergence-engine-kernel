---
backlog_item_uuid: e6b849f5-7fa7-495e-8dec-2c782d23a537
backlog_item_slug: clearance-and-personal-data-kinds
title: "Build the clearance and personal data kinds"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The kernel refuses a record of a workspace kind outside a workspace (a kind's repository value is enforced)"
concerns: [privacy]
cites_decisions:
  - {document_kind: decision, document_uuid: 04ab2a95-94d7-434e-9d8b-302d09d45cca, document_title: "Clearance and personal data are kernel kinds, held only in workspaces"}
---

# Build the clearance and personal data kinds

## What

Declare `clearance` and `personal_data` as kernel kinds, each with its template, its standard and its reader, as `decision:2026-12-08-clearance-and-personal-data-are-kernel-kinds-held-only-in-workspaces` rules: personal data read by the disclosure gate and the planned privacy check; clearance read by a disclosure check that skips an item only when an unexpired clearance covers that term for that use.

## Why It Matters

Until they exist, the kernel's routing rule that another person's information is released only with documented permission has no record and no check, and personal data has no home a fail-closed check can read.

## Context to Resume

Found during: The record-type generalization consideration.

The fields proposed so far: a clearance holds `granted_on`, `expires_on`, `clearance_basis` (permission, contract, public-source), `cleared_terms`, `cleared_records`, `allowed_uses`, `evidence_records`, `supersedes` and `retires`, with sections What Is Cleared and Limits; personal data holds `member_uuid` when the person is a member, `details` and `guarded_terms`, with section Why Held. `basis` and `covers_documents` collide with the grant's and the Change's fields, hence the qualified names. Each list is a `structure` field and needs its check before it ships.

## Intended Shape

Both kinds declared `repository: workspace`, their checks built with negative tests, and `backlog:privacy-check-for-engine-repositories` reading the guarded terms.
