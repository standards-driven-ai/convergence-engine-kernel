---
backlog_item_uuid: c3d5f470-e867-483f-9f48-9d8a01e88445
backlog_item_slug: a-cut-proposed-in-a-battery-run-is-confirmed-by-a-second-reviewer
title: "A cut proposed in a battery run is made only once a second reviewer confirms it"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-02
discovered_by: "A reviewer's cut in the Change-support work, which removed the only copy of a Decision's reason"
trigger: "on-request"
concerns: [guardrails, decision-records]
related_records:
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
  - {record_kind: backlog_item, record_uuid: da9af17a-3e56-4843-ac2f-10711e05c004, record_title: "The battery's text-reading guardrails check a pull request's Decisions before the maintainer reviews them"}
---

# A cut proposed in a battery run is made only once a second reviewer confirms it

## What

A reviewer in a battery run may propose cutting text, such as a sentence `guardrail:token-efficiency` finds restated. Today the session applies the cut on that reviewer's word alone. This item would make a proposed cut take effect only once a second reviewer, reading the cut and what it removes, confirms that nothing it removes is held nowhere else.

## Why It Matters

The known gap meanwhile: a cut can remove the only copy of something. In the Change-support work, a reviewer's cut removed the only statement of a Decision's reason, and nothing in the battery checked that the reason was held elsewhere before it went.

## Context to Resume

- Raised from the Change-support work's battery runs, where the lost reason was found after the cut.
- Related to `backlog:pre-review-of-decisions-before-ratification`: both change what the battery does to a Decision's text before the maintainer reads it, and a pre-review pass would apply this confirmation to the cuts it proposes.
- Open questions: which findings count as cuts (only deletions, or rewordings that drop a clause too); whether the confirming reviewer is another guardrail's reviewer or a second run of the same one; what it costs per run, measured as the battery's costs are (`guideline:review-battery` § Costs).

## Intended Shape

A step in the `review-battery` skill, after the reviewers report: each proposed cut goes to a second reviewer with the text it removes and the places the first reviewer said hold it, and the cut is applied only on confirmation; a cut not confirmed is reported and left.
