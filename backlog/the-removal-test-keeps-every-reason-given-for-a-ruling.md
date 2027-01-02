---
backlog_item_uuid: cad39123-688a-49db-89d5-2713ae96c4f9
backlog_item_slug: the-removal-test-keeps-every-reason-given-for-a-ruling
title: "The removal test for a Decision's passages keeps every reason given for its ruling"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-02
discovered_by: "The Change-support work's review battery run 5, after a cut removed a Decision's only stated reason"
trigger: "When the removal test for a Decision's passages is on the default branch, or on-request"
concerns: [decision-records, guardrails]
related_records:
  - {record_kind: backlog_item, record_uuid: c3d5f470-e867-483f-9f48-9d8a01e88445, record_title: "A cut proposed in a battery run is made only once a second reviewer confirms it"}
  - {record_kind: guideline, record_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, record_title: "Writing Records"}
---

# The removal test for a Decision's passages keeps every reason given for its ruling

## What

The removal test for a Decision's passages, which the Change-support work adds (`convergence-engine-kernel` `decisions/2026/12/2026-12-28-a-passage-a-decision-loses-nothing-without-is-cut.md` on the `kernel/change-support` branch, with its rule in § Decisions, 7, of `guideline:writing-records`, which that work renames), keeps the reasons given for or against an option. It should equally keep any reason given for the ruling itself, wherever the Decision states it: in the ruling, the Rationale or a consequence.

## Why It Matters

The known gap meanwhile: a reason for the ruling that is not tied to an option can be judged noise and cut. In that work's battery run 5 (`convergence-engine-kernel` `guard-log/2027-01-02-0229-r10-reorder-01a2d43b-fb1d-7066-9a3a-4a54fb29f415.yaml` on the `kernel/change-support` branch), a Decision's point gave its reason inside the ruling; a reviewer cut it from there as out of place, and it was the Decision's only statement of that reason, so it had to be restored in the Rationale.

## Context to Resume

- Related to `backlog:a-cut-proposed-in-a-battery-run-is-confirmed-by-a-second-reviewer`: that item would catch such a cut after it is proposed; this one keeps the test from proposing it.
- Where it would change: the removal test's wording in `guideline:writing-records` § Decisions, 7 (as that work renames it), the Decision that backs it, and `guardrail:token-efficiency`'s checklist item, whose reviewer is rewritten by `engine-review write-reviewers`.
- Open question: whether a reason found in the wrong section is moved to the Rationale, as run 5 did, or only reported.

## Intended Shape

The removal test names every reason for the ruling, and the evidence it rests on, among what a Decision cannot lose; a passage holding one is moved to the section that owns it, never cut, unless the same reason is stated elsewhere in the Decision.
