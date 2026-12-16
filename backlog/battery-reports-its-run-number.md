---
backlog_item_uuid: d28567cb-c0f7-4315-ab83-fb8b5cbd0225
backlog_item_slug: battery-reports-its-run-number
title: "engine-review reports which run of the battery this is"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "The review battery over the kernel-follow-ups change"
trigger: "The first time a session miscounts the battery's runs, or on-request"
concerns: [guardrails]
related_records:
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
---

# engine-review reports which run of the battery this is

## What

`guideline:review-battery` § When the Battery Runs has the session warn the maintainer and wait at the third run over the same work, counting from the branch's run logs. No tool counts the runs: `engine-review scope` and `new-run-log` do not say which run this is.

## Why It Matters

The known gap meanwhile: the session counts the runs itself from `guard-log/`. It can miscount, for example across sessions, after a rebase that forces a whole run, or on a branch carrying more than one request, since a run log records the branch and not the request.

## Context to Resume

- The rule: `decision:2026-12-15-the-review-battery-is-never-cut-short-and-waits-at-its-third-run` § Consequences.
- What the logs carry: `branch`, `reviewed_head`, and `reviewed_since` on a re-run (`guideline:review-battery` § Run Log).
- Open question: whether a run log should name the request it reviewed (a request UUID), so that two requests on one branch are counted apart.

## Intended Shape

`engine-review scope` prints the run number: the last whole run on the branch (no `reviewed_since`) and each re-run chained to it by `reviewed_since`. From the third run on, it adds the warning line the guideline requires. `new-run-log` records the number. Tests cover a first run, a re-run chain, and a whole run after a rebase, which restarts the count as `guideline:review-battery` § When the Battery Runs now reads; whether a whole run should restart the count is an open question for the maintainer, to settle before this item is built.
