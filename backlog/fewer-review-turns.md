---
backlog_item_uuid: ffc86a97-0134-4cf8-b6a6-d37be203cc0d
backlog_item_slug: fewer-review-turns
title: "Reviews that take fewer turns"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-19
discovered_by: "The reading-scope measurement and turn classification of the kernel's December battery runs, 2026-12-19"
trigger: "on-request"
concerns: [guardrails, efficiency]
related_records:
  - {record_kind: decision, record_uuid: 420d3dda-0e38-4ab4-bdc7-b9c533adcbfc, record_title: "Every review run records what it reviewed, its size and its full cost"}
---

# Reviews that take fewer turns

## What

Explore ways for a review to take fewer turns (requests to the model), keeping the turns that earn their place, and track turns by class over time so new kinds of turn show up.

## Why It Matters

Turns, not what is read, drive what a review costs. Each turn sends the reviewer's growing context again, billed as cache reads on every later request (Anthropic, "Pricing" § Feature-specific pricing > Prompt caching, https://platform.claude.com/docs/en/about-claude/pricing, read 2026-12-31; a turn as `registry:turn-classes` defines it), so in the kernel's December runs what reviewers read was about 3% of the context tokens they were billed for (`decision:2026-12-16-every-review-run-records-its-scope-size-and-full-cost` § Decision 6). A turn saved early saves its context on every later turn. Some turns are valuable and stay. The context tool is the model to follow: one call answers what several reads and searches would, so it means fewer turns and a more reliable review.

## Context to Resume

- **Where the figures come from:** each reviewer's `turns_by_class` in the run logs and backfills, classed by `registry:turn-classes`, which defines every class; `engine-review classify-turns` over a session, and `engine-review cost-trends` across runs (`guideline:review-battery` § Costs).
- **The stored baseline:** the backfills of the kernel's 20 December runs (2026-12-02 to 2026-12-09) carry turns by class for 329 reviewers and 3,911 turns, classed at the `backfilled_at_kernel_commit` they name. Turns per reviewer, the figure to compare:
  - all classes: 11.9 turns per reviewer, 21% of them the same class as the turn before;
  - reading the change: 3.3, of which listing what changed: 0.7;
  - reading reference material: 2.7;
  - searching: 1.8;
  - reading the battery's own files: 1.1;
  - re-reading: 1.1;
  - the report: 1.1 (34% of output tokens);
  - reading back a saved output: 0.5, after reading or listing the change in 132 of 151 cases;
  - history: 0.2; anything else: 0.1.
- **How the change was known:** each backfilled run's reviewed commits were taken from its log where it records them, and otherwise from the base its reviewers diffed against, up to the commit before its log. These inferred ranges are accepted as the baseline's.
- **What the turns found:** the backfills also carry each guardrail's findings by verdict class, counted from its reviewers' reports: 677 findings (237 violation, 32 escalation, 23 pending-approval, 385 advisory), 5.8 turns per finding. The blind readers give no verdicts, so their count is only the findings their comparison led to fix, which the run logs record. Turns per finding by guardrail run from 3.7 (decision-retrospective) to 18.8 (versioning-semantics), a figure to watch beside turns per reviewer so fewer turns never means fewer findings.
- **By guardrail:** ruling-conformance (20.0 turns per reviewer), reference-semantics (17.7), decision-retrospective (17.0) and standards-conformance (16.7) take 48% of all turns; the blind readers (explain-back) take 4.9.

## Intended Shape

- **One experiment at a time,** each measured against the stored baseline over several runs before the next begins, and only once the batch holding this measurement has merged. The first two, in order:
  1. **The whole diff at once:** give each reviewer the reviewed diff in its first request, rather than having it fetch the diff in parts; watch reading the change, listing what changed and reading back saved outputs.
  2. **The battery's own files and the changed-file list in the brief:** put the reviewer's definition, the review context and the list of changed files in its first request; watch reading the battery's own files and listing what changed.
- Later ideas, not yet weighed: let one context-tool call return several records; have a reviewer search once with every term it needs; write the report once at the end.
- Each run's turns per reviewer, by class and by guardrail, are compared with the baseline's, and a class that moves is looked inside, as `registry:turn-classes` § What the Counts Mean requires.
