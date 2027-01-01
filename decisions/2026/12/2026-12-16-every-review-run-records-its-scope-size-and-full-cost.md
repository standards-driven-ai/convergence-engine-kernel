---
decision_uuid: 420d3dda-0e38-4ab4-bdc7-b9c533adcbfc
decision_slug: 2026-12-16-every-review-run-records-its-scope-size-and-full-cost
title: "Every review run records what it reviewed, its size and its full cost"
record_schema_version: 1
scope: repository
decided_on: 2026-12-16
concerns: [guardrails, efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {record_kind: decision, record_uuid: 1713ae1b-36f2-4818-a690-679ececbab22, record_title: "A re-run of the review battery after fixes reviews only what the fixes changed", section: Decision}
  - {record_kind: decision, record_uuid: 1713ae1b-36f2-4818-a690-679ececbab22, record_title: "A re-run of the review battery after fixes reviews only what the fixes changed", section: Consequences}
  - {record_kind: decision, record_uuid: 9b771267-5af7-4ce4-87c2-694d34d3cbe0, record_title: "Usage costs are measured by a fast tool, never by agents reading transcripts, and fresh tokens are kept apart from cached ones", section: Decision}
  - {record_kind: decision, record_uuid: df1a2cf4-24f4-4453-917f-bc90bdbe66d6, record_title: "A file's shape changes only by new key names, readers are strict, and the kernel migrates", section: Decision}
related_records:
  - {record_kind: decision, record_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, record_title: "Measurement that costs tokens or time is an advanced opt-in"}
---

# Every review run records what it reviewed, its size and its full cost

## Challenge Statement

A run log (`guideline:review-battery` § Run Log) is the only committed record of what a battery run cost, and it cannot yet say what a review costs or why:

- **Cost was optional and merged.** The `cost` block was written only when the member had opted in to measuring, and it summed every kind of token into `approximate_tokens`. One block could leave out cache reads and look several times cheaper than its run was.
- **Reviewers were found by agent type.** `report-costs` counted only agents whose type started `guard-`. A battery whose reviewers ran as general-purpose agents measured as nothing.
- **Time counted pauses.** `wall_seconds` ran from the first reviewer's start to the last one's finish, so a run paused for hours, waiting on the maintainer, read as hours of work.
- **Size and scope were missing.** No log said how large the reviewed diff was, whether the run was a first pass or a re-run after fixes, or why each guardrail ran. With the cost of loading a reviewer's context unrecorded, nobody could tell whether cost follows the change or the standards a reviewer judges it against.

## Decision

1. **Run logs move to schema version 2**, stated as `record_schema_version` in each new log. A log stating none is at version 1 and stays valid as written. Version 2 requires:
   - **What changed:** `reviewed_since` (the commit the reviewed diff started from: the merge base on a first pass, the head last reviewed on a re-run), `reviewed_head`, `change_size` (files changed, lines added and removed), and `run_pass` (`registry:run-passes`), with `rerun_of_run_log_uuid` on a re-run after fixes.
   - **Why each guardrail ran or did not:** `guardrails.reasons`.
   - **What each guardrail found:** `guardrails.findings`, each guardrail that ran with every finding its reviewers reported, counted by verdict class, before any fix. `catches` still lists the findings that led to a change.
   - **The versions that ran:** `kernel_commit`, the commit of the kernel the tools ran from. With `reviewed_head` and each reviewer's model, it names the guardrails, reviewer templates and turn classes in force.
   - **Cost:** per reviewer and in total, requests, uncached input, cache writes by lifetime, cache reads and output, never merged into one figure; each reviewer's guardrail, agent type, model, effort where the harness records it, first request size, duration, tool calls and `--help` calls. A run not measured says so, `cost: {measured: false}`.
   - **Time,** when measured: active time (the reviewers' own durations summed), elapsed time with gaps longer than the repository's pause threshold left out, and the paused time apart.
2. **`new-run-log` fills every section itself**, from git and the harness's transcripts, and refuses a measured cost with no cache reads. A run has one log, and its `ran_at` is when the run began, which `engine-review start-run` records as the battery begins and `new-run-log` reads; it is never given by hand.
3. **A reviewer is known by its guardrail,** whatever agent type ran it: the battery tags each reviewer's task description `guard:{guardrail}`.
4. **A run log holds counts, models, effort levels and durations only:** no session ID, local path, transcript location, account name or task description.
5. **Past runs are backfilled, never edited.** A run logged before version 2 whose transcripts survive gains a separate `run_log_backfill` record beside its log, marked `backfilled`. It holds the run's cost and time and the kernel commit that wrote it; given the commits the run reviewed, what each reviewer read and its turns by class; and given them, each guardrail's findings by verdict class. It holds nothing of what the run reviewed. The kernel's runs are backfilled now, and each other repository's when its kernel pin moves to a kernel that can.
6. **What each reviewer read,** split between the change, the battery's own files, the reference material it judged the change against and anything else, is a standing measurement: every measured run log carries it, so changes in what reviews read show up over time. Each result is placed by its call's turn class (item 7), so a command decides before the paths it names, for reading as for turns. What reviewers read is about 3% of the context tokens they are billed for, so it is tracked to see that it stays small, while turns are what to reduce (item 7).
7. **What each reviewer's turns were spent on** is a standing measurement too: every measured run log carries each reviewer's `turns_by_class`, its turns and its turns that followed a turn of the same class, per class of `registry:turn-classes`. That registry is the one home of every class's definition and of the order the rules apply in, written so a figure can be explained in its words wherever it is presented. Classes nest (listing what changed is a kind of reading the change), and a turn is counted once, under its most specific class. Counts are compared only when classed by the same rules, which the kernel commit that wrote them names.

How to run it: `guideline:review-battery` § Costs and § Run Log.

## Rationale

The perspective that decided it is that a figure is worth publishing only if it can be traced to a run and cannot silently leave out its largest part. Cache reads are most of what a review reads, so a measured cost without them is refused rather than written. Keeping every kind of token apart lets any price list be applied later, where a merged figure fixes one guess about price forever; so the tool counts and never prices, and a compaction's requests, billed like any other, are counted like any other. A run that was not measured says so, so a reader can tell "not measured" from "cost nothing".

Matching reviewers by a tag in the task description, not by agent type, follows from how batteries are run: the kernel's December reviewers ran as general-purpose agents, and whatever agent type runs a reviewer, the session writes the short task description each delegation carries (Claude Code, "Create custom subagents" § Quickstart: create your first subagent, https://code.claude.com/docs/en/sub-agents, read 2026-12-31). The tag costs nothing and makes every reviewer visible.

A run is dated by its start, recorded by a tool, because the log is written after the fixes its findings send back, which can be hours later, and a time typed by hand can be wrong; recording the start also tells the log which reviewers belong to the run. Logging ends the run, so one run cannot gain two logs.

Elapsed time with long gaps left out answers "how long did the review take" rather than "how long was the session open". The threshold is a repository setting in `.engine-review.yaml`, beside the battery's other settings, rather than an environment variable or a new file.

Turns are recorded per reviewer, not as shares, because a share cannot show improvement: shares always add up to 100%, while turns per reviewer fall when reviews take fewer turns. The version of the classification rules is named by a commit, not a number, as `guideline:versioning` § Names requires; a run log's kernel commit names both the rules that classed its turns and the kernel guardrails that ran. The rules decide a turn by what its command does before the paths it names, since one path is read for different work: a history lookup or a search over a changed file is not reading the change.

Version 2 is a new schema rather than new optional keys, because the fields are required: a version-1 log could leave them out, so a reader needs the version to know whether a missing field is a gap. The version also tells apart the two shapes of what stays under an existing key: the `cost` block, whose keys version 2 replaces, and `reviewed_since`, which version 2 writes on a first pass too, naming the merge base. Logs are never edited once committed, so version-1 logs are not migrated: they stay readable at version 1, and the past runs whose transcripts survive gain a separate backfill record instead. That is why the run log is an exception to the rule that a kind's version rises with its template and its migration step: a kind written only by its tool has no template to keep in step, and a kind never edited has nothing to migrate.

**When to revisit:** when a harness stops recording usage per request, or the transcripts' layout changes so that `report-costs` finds nothing; or if the measurement opt-in is reconsidered, since an unmeasured run then records no cost at all.

## Options Considered

### A required version-2 shape, filled by the tool from git and transcripts (chosen)

**Advantages**

- Every new run log carries the same fields, so figures across engines compare without guessing which logs left something out.
- Nothing is typed by hand: what changed comes from git and the cost from the transcripts, so an agent cannot miscount.
- Old logs stay valid, and their missing figures are recovered beside them where the transcripts survive.

**Disadvantages**

- A run log is longer: one entry per reviewer.
- A measured run needs its session's transcripts on the machine that writes the log.

### Optional new keys on version 1

**Advantages**

- No schema version to raise.

**Disadvantages**

- A reader cannot tell a log that left a figure out from one written before the figure existed, which is the gap the request names.

### Record a single total in US dollars

**Advantages**

- One figure, ready to quote.

**Disadvantages**

- Prices differ by model and by cache lifetime (Anthropic, "Pricing" § Feature-specific pricing > Prompt caching and § Model pricing, https://platform.claude.com/docs/en/about-claude/pricing, read 2026-12-31), and change; a total fixed at writing time cannot be repriced, and it hides whether cache reads were counted.

## Consequences

- `record-kinds.yaml` raises `run_log` to schema version 2 and declares `run_pass`, `rerun_of_run_log_uuid`, `change_size` and `time`; `registry:run-passes` is new; `RUN_LOG` checks each log by the version it states; `pattern:run-log` states both kinds' shape. The kind has no template and no migration step, and a log stating no version is at 1 and never stamped. This revises `decision:2026-12-08-a-shape-changes-by-new-key-names-and-kernel-migrations` § Decision for an event kind written only by its tool and never edited, and `guideline:shapes-and-migrations` § Changing a Shape states the exception.
- The run log kind no longer stays at version 1; this revises `decision:2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed` § Consequences, whose backlog item for a stated version this Decision resolves.
- `reviewed_since` now also appears on a first pass, naming the merge base; this revises `decision:2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed` § Decision 3. Whether a run is a re-run is read from `run_pass`, not from whether `reviewed_since` is present.
- The cost block drops `approximate_tokens`, `fresh_tokens`, `agent_runs`, `agent_requests` and `wall_seconds` from version 2; this revises how `decision:2026-11-25-usage-costs-are-measured-by-a-tool-that-separates-fresh-from-cached-tokens` reports fresh tokens, which are now each kind apart, and how it accounts for model pricing, which is now left to the reader of the counts.
- `.engine-review.yaml` gains `run_log.pause_threshold_minutes` (`registry:configuration-keys`).
- `report-costs` and `new-run-log` look for a session under the repository's main checkout and each folder above it, or, when one is named with `--session`, in any project folder, and count only reviewers whose transcript names the repository's root, so batteries over other repositories in the same session are left out.
- The `review-battery` skill starts each run with `start-run`, tags each reviewer `guard:{guardrail}` and passes the session to `new-run-log` in place of a cost file. At version 1, `ran_at` was when the run was logged.
- `engine-review classify-turns` classes each reviewer turn by what it was spent on, so the turns that drive cost can be reduced class by class and tracked over time (`backlog:fewer-review-turns`); `registry:turn-classes` is new, and `cost-trends` sets turns per reviewer, by guardrail and by class, beside its findings by verdict class and the findings that led to a fix.
- `cost-trends` reports, per engine, cost against change size and, where the run recorded it, against what reviewers read.
- The `run_log_backfill` kind holds the backfills (`artifact-types/registry.md` § Run Log Backfill), written by `engine-review backfill-run-log`, which knows a reviewer launched before the tag by its description naming a guardrail the log says ran. A backfill names the kernel commit that wrote it, and, given the run's reviewed commits, carries what each reviewer read and its turns by class and, given them, each guardrail's findings by verdict class, so the December runs are the baseline later runs are measured against. Like every cost measure, it runs only for a member who measures battery costs. Another repository backfills its own version-1 run logs in the pull request that moves its kernel pin (`guideline:shapes-and-migrations` § Migrating).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
