---
pattern_uuid: 21a38536-9700-426b-b2c5-d7ab6e2bc603
pattern_slug: run-log
title: "A Review Battery Run Log"
record_schema_version: 2
scope: repository
standing: active
pattern_type: data-shape
related_paths: [src/convergence_engine_kernel/review/run_log.py, src/convergence_engine_kernel/review/backfill.py, src/convergence_engine_kernel/lint/checks.py]
---

# A Review Battery Run Log

## Applies To

The record of one review-battery run, the `run_log` kind, and the backfill that adds a measured cost to a run logged before schema version 2, the `run_log_backfill` kind (`artifact-types/registry.md` § Run Log and § Run Log Backfill). Both are YAML events written only by `engine-review new-run-log` and `engine-review backfill-run-log`, never by hand and never edited once committed, one run log per run, and read by `engine-lint` (`RUN_LOG`), `engine-review cost-trends` and whoever weighs a guardrail's value against its cost. When and how to write one: `guideline:review-battery` § Run Log. Why it holds what it holds: `decision:2026-12-16-every-review-run-records-its-scope-size-and-full-cost`.

## Shape

### A Run Log

The fields in this order. A log states `record_schema_version` second, right after its UUID, since it has no title; a log stating none is at version 1 and keeps the shape it was written in, so only `run_log_uuid`, `ran_at`, `branch`, `mode`, `lint` and `guardrails` (`ran` and `not_applicable`) are required of it.

| Field | Holds | Present |
| --- | --- | --- |
| `run_log_uuid` | A version 7 UUID, minted by the tool | always |
| `record_schema_version` | `2` | from version 2 |
| `ran_at` | When the run began, in UTC to the minute, as `engine-review start-run` recorded it and `new-run-log` read it, never given by hand (at version 1, when the run was logged); with the UUID it names the file | always |
| `branch` | The branch reviewed | always |
| `mode` | A value from `registry:battery-modes` | always |
| `reviewed_since` | The full, lowercase hash of the commit the reviewed diff started from: the merge base on a first pass, the head last reviewed on a re-run | from version 2 |
| `reviewed_head` | The full, lowercase hash of the commit reviewed; the next re-run starts from it | from version 2 |
| `run_pass` | A value from `registry:run-passes` | from version 2 |
| `rerun_of_run_log_uuid` | The run log whose `reviewed_head` this re-run started from | exactly when `run_pass` is `rerun-after-fixes` |
| `kernel_commit` | The full hash of the kernel the tools ran from: with `reviewed_head` and each reviewer's model it names the guardrails, reviewer templates and turn classes in force | from version 2 |
| `change_size` | `{files_changed, lines_added, lines_removed}` of the reviewed diff, generated and version-bump-only files left out; whole numbers | from version 2 |
| `lint` | `{findings: {CHECK_ID: count}}`: each lint check's findings before fixes | always |
| `guardrails` | `ran` and `not_applicable` (guardrail slugs), `not_blocking` (those of `ran` run beside a signed Change in a signing trial, only when any were); from version 2 also `reasons` (each guardrail that ran or was not applicable, and only those, with its reason in one line) and `findings` (below) | always |
| `catches` | The findings that led to a change, each `{by, class, note}`: the guardrail or check that found it, its verdict class, one line | when any |
| `cost` | A measured cost (below), or exactly `{measured: false}` | from version 2 |
| `time` | `{active_seconds, elapsed_seconds, paused_seconds, pause_threshold_minutes}`: the reviewers' own durations summed; first start to last finish with each gap longer than the threshold left out; those gaps; the threshold used | exactly when the cost is measured |

**`guardrails.findings`** maps each guardrail that ran, and only those, to `{violation, escalation, pending-approval, advisory}` (`pattern:review-findings`): every finding its reviewers reported, before any fix, each a whole number, zero included. A blind-reading guardrail's are the findings the comparison of its readers gave.

**A measured `cost`** holds `measured: true`, `totals` and `reviewers`, and optionally `closed_questions`, `domain` and `phases`:

- `totals` and each reviewer hold `requests`, `input_tokens`, `cache_write_5m_tokens`, `cache_write_1h_tokens`, `cache_read_tokens` and `output_tokens`, each kind apart, never summed into one figure; `totals.cache_read_tokens` is never 0.
- Each reviewer also holds `guardrail`, `agent_type`, `model`, `first_request_tokens` (everything it was given), `seconds`, `tool_calls` and `help_calls`, and `effort` where the harness recorded it.
- Each reviewer holds `reading`: `{change, battery, reference, other}`, each `{files, approximate_tokens}`, placed as `guideline:review-battery` § Costs says.
- Each reviewer holds `turns_by_class`: each class of `registry:turn-classes` it spent a turn on, `{turns, in_a_row}`, with `turns` at least 1 and `in_a_row` less than `turns`.
- `domain` (the engine's slug, or `kernel`) and `phases` (`first_pass`, `guardrails` and `rework`, each `{fresh_tokens, cache_read_tokens, requests}`) are present together, with `--phases`.

Never in a run log: a session ID, a local path, a transcript's location, an account name or a task description.

### A Backfill

At `guard-log/backfills/`, under the file name of the run log it adds to. The fields in this order:

| Field | Holds | Present |
| --- | --- | --- |
| `run_log_backfill_uuid` | A version 7 UUID, minted by the tool | always |
| `record_schema_version` | `1` | always |
| `backfills_run_log_uuid` | The `run_log_uuid` of the log it adds to | always |
| `backfilled` | `true` | always |
| `backfilled_on` | The date it was written | always |
| `backfilled_at_kernel_commit` | The full hash of the kernel that wrote it, which names the turn classes its counts follow | always |
| `cost` | A measured cost as a run log's, `reading` and `turns_by_class` only when the run's reviewed commits were given | always |
| `time` | As a run log's | always |
| `findings` | As `guardrails.findings`, for every guardrail the log says ran, counted from its reviewers' reports; a blind-reading guardrail's counts only the log's catches by it, so they are not compared with a version-2 log's | last, when given |

Nothing of what the run reviewed: that is not recovered.

## Example

A version-2 run log:

```yaml
run_log_uuid: 01a21fa3-e2dd-73f4-a26b-381ae0ac8b37
record_schema_version: 2
ran_at: 2026-11-27T17:40:00Z                 # with run_log_uuid, names the file: guard-log/2026-11-27-1740-kernel-example-01a21fa3-e2dd-73f4-a26b-381ae0ac8b37.yaml
branch: kernel/example
mode: agentic
reviewed_since: 9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b   # the merge base on a first pass; the head last reviewed on a re-run
reviewed_head: 4f1c2a9e0b7d3c5a8e6f1b2d4c7a9e0f3b5d8c1a    # the next re-run passes it as --since-reviewed-head
run_pass: first                              # or rerun-after-fixes, with rerun_of_run_log_uuid
kernel_commit: 7c1e0a9b3d5f2e8a6c4b1d9f0e3a5c7b2d4f6e8a   # the kernel the tools ran from: its guardrails and turn classes
change_size: {files_changed: 3, lines_added: 41, lines_removed: 7}
lint:
  findings: {REGISTRY_SYNC: 1}           # by check ID, before fixes
guardrails:
  ran: [standards-conformance]
  not_applicable: [versioning-semantics]
  # not_blocking: [hidden-choice]       # those of ran run beside a signed Change in a signing trial; only when any were
  reasons:
    standards-conformance: "3 reviewed path(s) on its surfaces (records, tooling)"
    versioning-semantics: "no reviewed path on its surfaces (records, tooling)"
  findings:                              # each guardrail that ran: all its reviewers' findings, by verdict class
    standards-conformance: {violation: 1, escalation: 0, pending-approval: 0, advisory: 2}
catches:                                 # findings that led to a change, one line each
  - {by: standards-conformance, class: violation, note: "a backlog item without a trigger"}
cost:                                    # {measured: false} when not measured
  measured: true
  totals: {requests: 21, input_tokens: 64, cache_write_5m_tokens: 48210, cache_write_1h_tokens: 0, cache_read_tokens: 812400, output_tokens: 5120}
  reviewers:
    - {guardrail: standards-conformance, agent_type: general-purpose, model: claude-opus-5-5, effort: medium, requests: 21, input_tokens: 64, cache_write_5m_tokens: 48210, cache_write_1h_tokens: 0, cache_read_tokens: 812400, output_tokens: 5120, first_request_tokens: 31200, seconds: 95, tool_calls: 19, help_calls: 0,
       reading: {change: {files: 4, approximate_tokens: 9100}, battery: {files: 2, approximate_tokens: 6200}, reference: {files: 3, approximate_tokens: 7400}, other: {files: 0, approximate_tokens: 0}},
       turns_by_class: {read-change: {turns: 6, in_a_row: 3}, list-change: {turns: 1, in_a_row: 0}, read-reference: {turns: 8, in_a_row: 4}, search: {turns: 4, in_a_row: 1}, read-battery-files: {turns: 1, in_a_row: 0}, report: {turns: 1, in_a_row: 0}}}
  domain: kernel                         # with --phases: the engine's slug, or kernel
  phases:                                # with --phases; each holds fresh_tokens, cache_read_tokens, requests
    first_pass: {fresh_tokens: 180000, cache_read_tokens: 2400000, requests: 140}
    guardrails: {fresh_tokens: 95000, cache_read_tokens: 1900000, requests: 60}
    rework: {fresh_tokens: 30000, cache_read_tokens: 500000, requests: 25}
time: {active_seconds: 95, elapsed_seconds: 95, paused_seconds: 0, pause_threshold_minutes: 10}   # when measured
```

