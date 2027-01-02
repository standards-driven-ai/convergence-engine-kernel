---
backlog_item_uuid: da9af17a-3e56-4843-ac2f-10711e05c004
backlog_item_slug: pre-review-of-decisions-before-ratification
title: "The battery's text-reading guardrails check a pull request's Decisions before the maintainer reviews them"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [idea]
discovered_on: 2027-01-01
discovered_by: "The maintainer's review of the kernel-follow-ups and steward-threads Decisions"
trigger: "on-request"
concerns: [guardrails, decision-records, efficiency]
related_records:
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
---

# The battery's text-reading guardrails check a pull request's Decisions before the maintainer reviews them

## What

An idea to evaluate, not a priority for now. Before the maintainer reviews the Decisions a pull request adds or changes, the battery's guardrails that read a record's text (such as `guardrail:explain-back`, `guardrail:standard-form`, `guardrail:hidden-choice` and `guardrail:external-claims`) run over those Decisions alone, and their fixes are made first. The maintainer then approves text that has already been checked.

## Why It Matters

The known gap meanwhile: the battery runs only once the work is ready to merge, after ratification (`guideline:review-battery` § When the Battery Runs), so the maintainer reads and approves Decisions before any guardrail has read them. When a guardrail's finding then changes a Decision's text, the ratified text is not the text that merges, and the Decision is ratified again; where a change needs no ruling, a standing allowance from the maintainer lets it be ratified again without a new review, but that allowance is given pull request by pull request.

## Context to Resume

- Raised during the maintainer's review of the kernel-follow-ups and steward-threads Decisions, on 2027-01-01.
- Conditions it would run under: only once a Decision is final and no longer being iterated on, so a pass is not spent on text that will change again; and only if it adds little token cost, measured as the battery's costs are (`guideline:review-battery` § Costs).
- Open questions: which guardrails count as reading text; whether the later whole battery may skip those guardrails over Decisions unchanged since the pre-review, or runs them again; what marks a Decision as final.

## Intended Shape

An `engine-review` option, or a battery mode, that scopes a run to the Decisions a pull request adds or changes and selects only the text-reading guardrails, with its own run log. Evaluated by measuring its cost against the battery runs it saves and the re-ratifications it avoids over a few pull requests, before it becomes a step anyone must take.
