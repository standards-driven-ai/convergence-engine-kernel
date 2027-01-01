---
backlog_item_uuid: 5d1cf355-262e-4dc1-8e8b-d8d8908405bc
backlog_item_slug: a-battery-run-cannot-be-abandoned-midway
title: "A session cannot end or drop guardrails partway through a battery run"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "The maintainer, answering questions on the pull request that drafted the battery's budget rule"
trigger: "A session is found ending or leaving guardrails out partway through a battery run, or the battery's tooling is next changed after this item merges"
concerns: [guardrails, session-conduct]
related_records:
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
  - {record_kind: guideline, record_uuid: 0041f62a-cb11-4c82-9264-885655a2f7d8, record_title: "Stop Guard"}
  - {record_kind: decision, record_uuid: 0d7d799c-a24d-4504-9ed7-043ea17d9ef5, record_title: "The review battery is never skipped or cut short to save budget, runs at most three times, waits only when its third run still finds a violation, and reviews a backlog-only change with lint and two guardrails"}
---

# A session cannot end or drop guardrails partway through a battery run

## What

`guideline:review-battery` § When the Battery Runs says a run is never skipped or cut short to save budget, but nothing enforces it. A session can end partway through a battery run, or leave selected guardrails out, and nothing stops it or records the gap.

## Why It Matters

The known gap meanwhile: the rule rests on the session following it. Checked 2026-12-15:
- The stop guard holds a session only to procedure runs it started and to an engine's own conditions (`guideline:stop-guard` § Conditions). The battery is not a procedure: the `review-battery` skill starts no procedure run, and the only battery-related procedure covers owed closed questions (`procedures/answer-owed-closed-questions.yaml`).
- `engine-review new-run-log` writes `guardrails.ran` from the scope, the guardrails selected, not from the reports received (`review/battery.py` `write_run_log`). So a run log reads as whole even when reviewers were left out or stopped early.
- No condition in `.engine-stop-guard.yaml` knows of a battery run in progress.

## Context to Resume

- The rule: `decision:2026-12-15-the-review-battery-is-never-cut-short-and-waits-at-its-third-run`.
- The stop guard already accepts a skip only with a reason the procedure lists, and never for budget or wanting to stop (`guideline:stop-guard` § Conditions), which is the guarantee this needs.
- Open: whether a reviewer that fails (a harness error, a refused model call) should be a listed skip reason, reported as partial, or retried.

## Intended Shape

**Defined target:** the `review-battery` skill starts a procedure run for each battery run, with one step per selected guardrail (and the blind readers), so the stop guard holds the session until each step is recorded done with its report, or skipped with a listed reason that is never budget. `new-run-log` reads that run: it writes `guardrails.ran` from the steps done, and records any guardrail not done as partial, so a log never reads as whole when it was not. Tests cover a whole run, a session stopping partway (blocked), and a skipped guardrail (recorded as partial).
