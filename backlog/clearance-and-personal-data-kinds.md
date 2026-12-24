---
backlog_item_uuid: e6b849f5-7fa7-495e-8dec-2c782d23a537
backlog_item_slug: clearance-and-personal-data-kinds
title: "Build the clearance and personal data kinds"
record_schema_version: 4
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-08
trigger: "The kernel refuses a record of a workspace kind outside a workspace (a kind's repository value is enforced)"
concerns: [privacy]
cites_decisions:
  - {record_kind: decision, record_uuid: 04ab2a95-94d7-434e-9d8b-302d09d45cca, record_title: "Clearance and personal data are kernel kinds, held only in workspaces"}
---

# Build the clearance and personal data kinds

## What

Declare `clearance` and `personal_data` as kernel kinds, each with its template, its standard and its reader, as `decision:2026-12-08-clearance-and-personal-data-are-kernel-kinds-held-only-in-workspaces` rules: personal data read by the disclosure gate and the planned privacy check; clearance read by a disclosure check that skips an item only when an unexpired clearance covers that term for that use.

## Why It Matters

Until they exist, the kernel's routing rule that another person's information is released only with documented permission has no record and no check, and personal data has no home a fail-closed check can read.

## Context to Resume

Found during: The record-type generalization consideration.

The fields proposed so far: a clearance holds `granted_on`, `expires_on`, `clearance_basis` (permission, contract, public-source), `cleared_terms`, `cleared_records`, `allowed_uses`, `evidence_records`, `supersedes` and `retires`, with sections What Is Cleared and Limits; personal data holds `member_uuid` when the person is a member, `details` and `guarded_terms`, with section Why Held. `basis` and `covers_records` collide with the grant's and the Change's fields, hence the qualified names. Each list is a `structure` field and needs its check before it ships.

## Intended Shape

Both kinds declared `repository: workspace`, their checks built with negative tests, and `backlog:privacy-check-for-engine-repositories` reading the guarded terms.
