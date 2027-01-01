---
backlog_item_uuid: 565d565d-9c57-401a-945e-888c21e87be7
backlog_item_slug: pull-request-description-template
title: "A pull request description template with Requested and Questions for the maintainer"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-15
discovered_by: "The steward's requests to kernel and engine sessions"
trigger: "On-request; or the next time a pull request is opened without a Requested section or with questions buried in prose"
concerns: [change-control, documentation]
related_records:
  - {record_kind: guideline, record_uuid: caa73328-4f82-42eb-a609-68ee87951f18, record_title: "Repository Routing"}
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
---

# A pull request description template with Requested and Questions for the maintainer

## What

No template gives a pull request's description its shape. Sessions are asked (for example in the steward's request 01a27cc1-6a21-72aa-b14b-cdf3a0253245) to include a "Requested" section (the request, by its UUID, with no quotation of private material) and a "Questions for the maintainer" section (each question with a stable ID, its full context, the options and a recommendation), but each writes them from the request's brief, so their order, names and completeness vary, and the review battery's guardrails that read the description (`intake-completeness`, `decision-retrospective`, `hidden-choice`) meet a different shape each time.

## Why It Matters

The known gap meanwhile: questions for the maintainer are missed or under-specified, and a reviewer cannot rely on finding the request and the open questions in one place.

## Context to Resume

- What exists: the battery drafts the description (`guideline:review-battery` § The Review Battery, 2), and the `review-battery` skill saves it to `.claude/guard-reports/{date}-{branch}.description.md` (its Description step) and fills a guard report section into it (the skill's Summarize step). The engine repository templates carry `.github/workflows/` but no `.github/pull_request_template.md`.
- Options: a GitHub `pull_request_template.md` written by the scaffold (that GitHub reads such a file, and whether other git hosts do, is not checked here: TODO(verify)); or a kernel template that `engine-review` renders into the description file, which works on any git host; this item prefers the latter, since nothing else in the kernel's review tooling depends on one host.
- The sections to settle: Summary; Requested (request UUID, each ask and its outcome: done, deferred, declined); Changes; Awaiting ratification (the Decisions drafted); Questions for the maintainer (ID, context, options, recommendation); Checks run; Guard report.

## Intended Shape

A host-neutral template in `templates/` holding those sections, rendered into the description file by a kernel command and copied into new engines by the scaffold; the guardrails that read the description name its sections; a lint or review check flags a description missing Requested or listing a question without an ID and a recommendation.
