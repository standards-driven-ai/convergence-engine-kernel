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

Turns, not what is read, drive what a review costs. Each turn re-reads the reviewer's growing context, so in the kernel's December runs what reviewers read was about 3% of the context tokens they were billed for. A turn saved early saves its context on every later turn. Some turns are valuable and stay. The context tool is the model to follow: one call answers what several reads and searches would, so it means fewer turns and a more reliable review.

## Context to Resume

- What turns are spent on, from `engine-review classify-turns` over 3,911 reviewer turns in 20 kernel battery runs (2026-12-02 to 2026-12-09):
  - reading the change: 28.6% of turns;
  - reading reference material: 27.0%;
  - searching: 14.0%;
  - reading the battery's own files: 9.5%;
  - the report: 9.1% of turns and 34.3% of output tokens;
  - re-reading a file or record already read: 7.1%;
  - history: 2.5%;
  - anything else: 1.1%.
- Per guardrail the mix differs:
  - Reference reading is 33% to 39% of turns for decision-retrospective, reference-semantics, ruling-conformance and standard-form.
  - Blind readers (explain-back) spend 21% of turns on the battery's own files and 25% re-reading.
- Where the figures come from: `guideline:review-battery` § Costs; `decision:2026-12-16-every-review-run-records-its-scope-size-and-full-cost`.
- Turns could be cut in ways like these, none yet weighed:
  - give each reviewer the diff and its own definition in its first request, rather than having it fetch them;
  - let one context-tool call return several records;
  - have a reviewer search once with every term it needs;
  - write the report once at the end, rather than in pieces.

## Intended Shape

- Each idea is tried on a run, and the turns by class are compared before and after.
- The turn classes are recorded in each measured run log, per reviewer, so `cost-trends` can show them over time and new cases show up as a growing `other`.
- The classes are revised when `other` grows or a class no longer separates what matters.
