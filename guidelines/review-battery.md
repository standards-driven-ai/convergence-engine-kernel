---
guideline_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568
guideline_slug: review-battery
title: "Review Battery"
record_schema_version: 2
standing: active
---

# Review Battery

The contract every guardrail and every review-battery run follows, in the kernel and in every engine. Why the battery is a kernel tool and each repository selects its own guardrails: `decision:2026-11-27-the-review-battery-is-a-kernel-tool`. The `guardrail` record kind's fields: `artifact-types/registry.md` § Guardrail.

## What Qualifies as a Guardrail

A guardrail answers one narrow question against a written standard or a deterministic artifact, so that independent runs reach the same findings. A check that needs a judgment call the standards do not settle is reshaped until it is decidable, or it is not a guardrail. A check code can decide alone belongs in `engine-lint`, not in a guardrail.

The kernel's guardrails are listed in `guardrails/registry.md`; an engine adds its own in its own `guardrails/`, under slugs the kernel does not use. A slug defined by both the kernel and an engine is refused.

## Selecting Guardrails

Each repository selects the guardrails that apply to it in `.engine-review.yaml`. Every key it takes, with its values, default and description, is in `registry:configuration-keys` § .engine-review.yaml.

`base` is read as committed on the repository's default branch (`origin/HEAD`, else `init.defaultBranch`, else `main` or `master`), never from the change under review; `--base` overrides it for one run. A run is refused when neither resolves, or when the base already holds the change's head (an empty diff, or one that would hide the change's own commits). A surface glob `dir/**` is everything under `dir`, and a glob without a slash names a root file. A model is always a full ID, never an alias. `change_signer` is resolved for each Change from the paths it touches, as committed at its merge base: it cascades by directory, each path taking its own setting, and a Change needs a signature only for the paths whose setting requires one (`guideline:configuration` § Configuration Cascades by Directory; `decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned`).

`engine-scaffold create` writes a new engine's `.engine-review.yaml` (the kernel's own selection, mapped to an engine's layout, as a starting point), its reviewer files, a `review` task, the reviewer-file check in its pre-commit hook and the CI workflow. A selected guardrail runs when at least one changed path is on one of its surfaces. `engine-review scope` lists each guardrail as `run`, `not applicable` (selected, but no changed path is on its surfaces) or `not selected` (available, but this repository does not select it). Neither of the last two makes a run partial.

**Backlog-only changes** run lint and only `guardrail:privacy-and-forbidden-names` and `guardrail:external-claims`, each where the repository selects it and a changed path is on its surfaces. A change is backlog-only when every path the whole request changes, generated files included, is a backlog item at its kind's home, `backlog/{slug}.md` (`artifact-types/registry.md` § Backlog Item); the battery's own run logs (§ Run Log) record a review of the change and are not counted. Nor is the request's Change record when it is the request's only Change and every path it covers is a backlog item: it records the backlog work and puts nothing else in force. A Change record covering any other path, or a second Change, gives the whole battery. The backlog's `README.md` is not a backlog item, and the backlog keeps no index of its items, so a change to the README is not backlog-only. `engine-review scope` lists every other selected guardrail as `not applicable`, held for a backlog-only change, and `engine-review new-run-log` records them so: only the guardrails that ran are under `ran`. A re-run (§ When the Battery Runs) takes the whole request's answer, so fixes that touch only backlog items never narrow a request that changes anything else. Why: `decision:2026-12-15-the-review-battery-is-never-cut-short-and-waits-at-its-third-run`.

**Private forbidden strings** (a name that must never appear, which committing would itself disclose) go in `.engine-review.local.yaml`, under the same `forbidden_strings` key and nothing else. It is git-ignored and read from the main checkout, so one file serves every worktree; a worktree's own file adds to it, never replaces it. The review context and the gates count the strings the base commit lists, then the change's and the local files': a change can add a string, never drop one. The review context reports a match by the string's number and location, never its text, and no finding repeats it.

## Forbidden Strings in the Hooks

The pre-commit and pre-push hooks refuse a forbidden string mechanically, with no model, before anything reaches the battery or the remote: `engine-review check-forbidden-strings --staged` (pre-commit) and `--pushed` (pre-push), in the kernel and in every engine the scaffold writes. Why: `decision:2026-12-16-the-hooks-refuse-a-forbidden-string-a-commit-or-push-adds`.

1. **The strings in force are the battery's** (§ Selecting Guardrails, private forbidden strings): those the base commits, then the working tree's `.engine-review.yaml`, then the git-ignored `.engine-review.local.yaml` of the main checkout and of the worktree. The base is `HEAD` for a commit, and the remote's commit for each pushed ref the repository holds.
2. **Only what is added is checked**: for a commit, the staged changes; for a push, every commit no remote-tracking ref holds, each against its first parent, so a string one commit adds and a later one removes is still refused. Matching is the battery's, case-insensitive and within each string's `paths`, over added lines and the paths the change adds: a new file's path, or a renamed file's new path when its old one lacked the string. Text already in the repository never blocks a commit or a push: a file whose path or other lines already carry a string can be edited, renamed or deleted.
3. **A match blocks**, reported by the string's number in that order and its path, line and, for a push, commit; never by its text. A list that cannot be read or a base whose configuration does not parse also blocks.
4. With no strings in force, as in CI, which has no local file, the check passes and says so: `0 forbidden string(s) in force`.

## When the Battery Runs

The battery is expensive, so it runs once, when the work is ready to merge: after every requested item is done (or the ratifier has agreed to defer the rest) and committed, and after any ratification or sign-off the change needs is given, so the reviewers read the final change. A draft pull request may be open long before. It does not run on each commit. It runs again only when its findings send work back, and then it reviews only what the fixes changed, never the whole change again: pass `--since-reviewed-head` the head the battery last reviewed to `engine-review scope`, `write-context`, `explain-back`, `run-hybrid` and `new-run-log`, so the diff runs from that head and only the guardrails whose surfaces it touches are selected. That head is the one noted when the run being fixed began, or, from a later session, the `reviewed_head` of the branch's last run log; without either, the battery runs whole. `--since-reviewed-head` narrows only the reviewed diff and the selection: the Change records and the sign-off the request's paths require are still read from the whole change, and the configuration from the merge base. It must be an ancestor of the head under review and hold the change's merge base, or the tools refuse it; a branch rebased since the last run is reviewed whole (`decision:2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed`). Lint is cheap and runs on every commit, through the pre-commit hook, and again in CI on every pull request (`.github/workflows/pre-commit.yml`, which runs `task pre-commit -- --lint-since HEAD^1`, so lint's title and pull-request-citation checks cover every record the request changes, read from the merge's first parent, its base). That GitHub lists the base first is git's convention and what GitHub was seen to produce, not something GitHub's documentation states; the workflow's comments cite both and say what breaks if it changes, and a step before lint fails the run if the merge's second parent is not the pull request's head.

**Never skipped or cut short to save budget.** The battery runs whenever this section says it runs, and each run covers every selected, applicable guardrail over its diff: no guardrail is left out, no reviewer is stopped early, and no run is skipped to save tokens, time or money. A run that did not cover its diff is reported as partial whatever the reason (§ Findings).

**Up to three runs; only a third run still finding a violation waits.** The battery runs at most three times over the work on a branch: the first run and up to two re-runs after fixes. A run that finds no violation ends the battery, at any of the three. When the third run still finds a violation, the session warns the maintainer, says why the battery is still finding issues and what it would change next, and waits for the maintainer's input. It neither starts a fourth run on its own nor quits leaving the findings unreported. The maintainer may direct more runs, a change of approach, or a waiver (§ Findings). The count is read from the branch's run logs (§ Run Log): the last whole run (one with no `reviewed_since`) and each re-run after it, so a branch carrying more than one request counts their runs together. A whole re-run, after a rebase for example, starts the count again; its log records why (`whole_rerun_reason`) and names the run it follows (`follows_run_log_uuid`), so the earlier runs stay linked. Why: `decision:2026-12-15-the-review-battery-is-never-cut-short-and-waits-at-its-third-run`.

## The Review Battery

The `review-battery` skill runs it. Each run:

1. **Lints first**, so no reviewer spends turns on what lint already knows.
2. **Drafts the description**, so the guardrails that read it can run.
3. **Scopes once.** `engine-review scope` selects the guardrails; `engine-review write-context` writes the review context: the diff command, the changed files with their surfaces and changed sections, the generated files and the version-bump-only files left out (a file whose every changed line is a `version` line in YAML or TOML; it still selects the guardrails over its surfaces, so versioning checks it), the guardrails selected, forbidden-string matches, the lint output, and what the change touches: what governs each changed file, what each newly cited record is, and what cites each changed record, answered whole by `engine-context-retrieval`. Every reviewer reads it first, reads only the hunks its checklist needs, and asks `engine-context-retrieval` before searching for anything else.
4. **Runs the reviewers** of each selected guardrail, in parallel, each seeing only the inputs its review pass permits (`registry:review-passes`).
5. **Gates**: findings are fixed or waived (§ Findings) before the pull request is marked ready or merged.
6. **Reports** once, in `.claude/guard-reports/` (git-ignored), summarized in the description.
7. **Logs** the run (§ Run Log).

## Battery Modes

A run's mode (`registry:battery-modes`) is the one passed to the `review-battery` skill, else `default_mode`. Why hybrid guardrails exist and what they may send: `decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates`.

- **`agentic`:** every selected guardrail runs as its agents.
- **`hybrid`:** `engine-review run-hybrid` runs first. A hybrid guardrail plans in code: it finds every item in the change, settles what code can, and asks one narrow closed question (yes/no or a fixed choice, answered with probabilities) per remaining item. Questions sharing a state share one request. An answer at or above the guardrail's confidence threshold (`closed_questions.confidence`) becomes a finding or a pass; anything below it, and any request that failed or was withheld, becomes an item for that guardrail's own agent, which adjudicates only those. Guardrails without a hybrid form run as their agents. An engine's own hybrid guardrails run beside the kernel's in the same run (`guideline:engine-guardrails`).
- **`shadow`:** both. The agents run every guardrail and their findings gate the pull request; the hybrid guardrails run beside them, and `engine-review compare` sets the two side by side, every unmatched finding on either side listed for a person to adjudicate. `engine-review evaluate` scores today's hybrid guardrails on a past change against a reference list of what a review found there, one line per evaluation in `guard-log/hybrid-comparisons/experiments.jsonl`, so changes to them are judged one at a time.

**What may be sent.** Two things leave the machine, and only the first is gated:

- **Closed questions** go to the closed-question service past two gates, both fail-closed (`src/convergence_engine_kernel/review/hybrid/disclosure.py`). A repository with a lint configuration (`.engine-lint.yaml`: the kernel, an engine) is framework content and may be sent; any other is treated as a workspace and is sent only when its `.engine-review.yaml` records its owner's permission, `closed_questions.workspace_content_permitted_by`, the member's mark (`artifact-types/registry.md` § Decision) with capability `permit-workspace-content`. Whatever the repository, a request carrying a forbidden string, committed or private, is withheld and its items go to the agent; the string is never reported. Each string the request sends is matched, normalized (Unicode NFC, case folded, whitespace collapsed). The gates read the marker, the permission and the committed strings from the base commit (the merge base with `base`, itself read from the default branch), so a change can close the gate reviewing it but never open it: the marker and the permission count only when the base and the change both hold them, and the forbidden strings of both count. A base that cannot be resolved or read refuses the run.
- **The agents and the working session** read the repository, personal details included, on the models the agent harness runs. Nothing here gates them. Every agent, fixture reviewers included, is a subagent of the interactive session; only the blind readers may run headless (§ Session Agents).

The `closed_questions` key holds `model` (the service's model ID; the realization that serves it is chosen by its prefix), `input_price_per_million_tokens` (quoted, for cost estimates), `confidence` (`default`, 0.8 unless set, and `by_guardrail`), `maximum_questions_per_request` (48), `maximum_parallel_requests` (8), `reask_with_options_reversed` (false: ask an uncertain choice again with its options reversed and average the two) and, in a workspace only, `workspace_content_permitted_by`. The service's API key is read from the environment, else from the git-ignored `.env` at the main checkout.

## Standard Module Closed-Question Guardrails

A standard module may declare checks that ask one closed question per item (`artifact-types/registry.md` § Standard Module Manifest, Closed-question providers). Each declares its question and a review-agent form, so every check runs for every group, whether or not it has the closed-question service or an account with credits for it. `engine-review closed-questions --provider {slug} [--session-id {id}] {record …}` runs one standard module's checks on records, in or outside the battery:

- **The service answers** where `closed_questions` is configured, a client can be made, and the disclosure gates (§ Battery Modes, What may be sent) permit the repository's content. Who wrote or supplied a record makes no difference: it is checked the same way, and the gates decide only whether it may go to the service.
- **Everything else is owed to the check's review agent, a subagent of the session, never a pass:** an answer below the confidence threshold, a failed request, a request withheld for a personal detail, and every item when the service is not configured or not permitted. Nothing is answered headless (§ Session Agents). The run lists each owed item, writes them with their checks' review-agent forms to `.claude/guard-reports/{date}-{branch}.closed-questions-{slug}.md`, and exits 3; given `--session-id`, it records them as a run of the kernel's procedure `answer-owed-closed-questions`, which `engine-procedure open`, and so the stop guard, report until each item's `answer` step is recorded. The session's review agent answers each from the brief, yes or no with the passage that decided it; a no is a finding under the check's ID.
- **Each finding quotes the passage that decided it:** the review agent's quotation, or the item the service judged.
- **Exit codes:** 0 when every item passed, 1 when there are findings and nothing is owed, 3 when anything is owed.

In the battery, `engine-review write-context --session-id {id}` runs them, in every mode and with no separate command: each closed-question provider of a standard module the repository selects or holds, over the change's records of that standard module's kinds (a record by the `{kind}_uuid` in its front matter). The review context gains a section listing their findings, which gate as violations do, and their owed items, which go to a review agent in the session before the gate.

## Agent Definitions

`engine-review write-reviewers` writes, from the guardrail records, one harness-neutral agent definition per reviewer in `.agent-definitions/agents/` (`guard-{slug}` for a `checklist` guardrail; `guard-{slug}-reader-a` and `-reader-b` for a `blind-reading` one), on the models `agent_models` pins, and the `review-battery` skill in `.agent-definitions/skills/`. `engine-harness install` renders them into each harness's own files (`guideline:harness-support` § Agent and Skill Definitions). Each definition carries its guardrail's question, checklist and findings rules and `pattern:review-findings` § Shape, so a reviewer needs no other file to know its task. The guardrail record stays the owner: the definitions are rewritten, never edited, and `engine-review write-reviewers --check`, run by the pre-commit hook, fails when they differ from what the records and the configuration produce. Generated definitions no selected guardrail needs are removed; a hand-written definition is never touched.

## Session Agents

Nothing in the battery runs a model headless, except a blind reader: a headless run cannot ask a person, and a harness may skip hooks in one. A blind reader asks no one and changes nothing, and must be given the diff and nothing else, so a session may run each reader headless, given only its task file, which carries everything it needs (`decision:2026-11-27-the-blind-readers-run-on-haiku-and-sonnet`). Where a tool needs an agent's answer, it writes the agent's whole task to a file under `.claude/guard-reports/` and prints one line per agent, `launch`, the agent, the prompt to launch it with and the file to save its answer to, separated by tabs; the session launches each agent with exactly that prompt, in parallel, and saves each answer where the line says.

`engine-review explain-back --guardrail {slug}` does this for a `blind-reading` guardrail's two readers. Their shared task is the reviewed diff (generated and version-bump-only files left out) under one line of instruction, and the launch prompt names only that file, so a reader is given the diff and nothing else: no description, no intent, no review context. Where a reader is rendered for OpenCode, a `headless` line follows its `launch` line: the reader, `opencode`, and the shell command that runs it headless there on its pinned model, saving its answer where the launch line says (`guideline:harness-support` note 13). The session then compares the two explanations as the guardrail's Findings section says.

## Testing a Guardrail

A guardrail's fixtures (`pattern:guardrail-fixture`) are changes whose right answer is known. `engine-review run-fixtures --guardrail {slug} --fixtures {directory}` writes each fixture's task (its description and diff) and prints a launch line per fixture for the guardrail's generated reviewer (§ Session Agents); once the session has saved every answer, the same command with `--answers {the directory it printed}` scores them. With `--mode hybrid` it runs each fixture through the guardrail's hybrid form instead. Either way it reports the hit rate: how many it got right, how many it found of those that should be found, and how many false alarms. Keep cases on both sides, so a guardrail that flags everything scores no better than one that flags nothing.

## Costs

`engine-review report-costs` reads each review agent's tokens, requests and time from the agent harness's own transcripts, adds a hybrid report, and prints a table and the run log's `cost` block. Measuring is an advanced opt-in (`decision:2026-11-26-measurement-is-an-advanced-opt-in`): the command reports only when the member it names with `--member-uuid` (else the group) has `advanced.measurement.battery_costs` on in `group-configuration.yaml` (`guideline:configuration` § Measurement Settings), and otherwise says the run was not measured. A run logs `cost` only when it was measured. It reports fresh tokens (uncached input, cache writes and output) apart from cached tokens (cache reads), since they are priced differently, and accounts for model pricing and compaction; costs are never worked out by an agent reading transcripts (`decision:2026-11-25-usage-costs-are-measured-by-a-tool-that-separates-fresh-from-cached-tokens`).

**Phases.** With `--phases`, the block also carries `domain` (the engine's slug from `engine.yaml`, or `kernel`) and `phases`: fresh tokens, cache reads and requests for the `first_pass` at the work, the `guardrails`, and the `rework` the guardrails led to. The main session's own requests are read from its transcript (usage only) and placed by time; a review agent's run (`guard-*`) always counts under guardrails; any other agent goes by its start. Guardrails begin when the first review agent starts and rework when the last agent of that first wave finishes, unless `--guardrails-from` and `--rework-from` say otherwise; `--first-pass-from` and `--until` bound the work (by default, the session's first and last requests). Give `--first-pass-from` whenever the session did other work before this change. Why the split is drawn this way: `decision:2026-12-07-guardrails-cost-is-measured-by-phase-from-the-session-transcript`.

**Across runs.** `engine-review cost-trends REPOSITORY… [--graph FILE.svg]` reads every run log in the repositories given and prints, per domain, the median increase over the first pass that the guardrails add and that rework adds, each with its range and run count, for fresh and for cached tokens, a headline sentence per domain, and the count of runs whose logs carry no phases (counted apart, never mixed in). `--graph` writes a small SVG of the fresh-token increases.

## Run Log

A brief, committed record of every battery run, so the value of each guardrail and lint check can be judged against its cost over time: the `run_log` record kind (`artifact-types/registry.md` § Run Log), at `guard-log/{YYYY-MM-DD}-{HHMM}-{branch-slug}-{run-log-uuid}.yaml` in the repository changed (the time is `ran_at` in UTC, then the run's own UUID, so two runs on one branch in the same minute never collide), one file per run, never edited once committed, so parallel sessions never conflict. `engine-review new-run-log` writes it with a minted time-ordered UUID, the branch, the mode, the head reviewed (`reviewed_head`, with `--head` when it is not HEAD; on a re-run also `reviewed_since`, from `--since-reviewed-head`; each a full, lowercase commit hash, checked by `RUN_LOG`), the run log it follows (`follows_run_log_uuid`: the branch's latest run log that the merge base does not hold, so every run after the first links the one before it) and the guardrails from the scope; on a whole run that follows another, pass why it reviewed everything again (`--whole-rerun-reason`, recorded as `whole_rerun_reason`; refused on any other run); pass the lint findings seen before fixes (`--lint-finding CHECK_ID=COUNT`) and, when the run was measured, the `cost` block `report-costs` printed (`--cost`), then add each catch before committing. `engine-lint` checks every run log.

```yaml
run_log_uuid: 01a21fa3-e2dd-73f4-a26b-381ae0ac8b37
ran_at: 2026-11-27T17:40:00Z                 # with run_log_uuid, names the file: guard-log/2026-11-27-1740-kernel-example-01a21fa3-e2dd-73f4-a26b-381ae0ac8b37.yaml
branch: kernel/example
mode: agentic
reviewed_head: 4f1c2a9e0b7d3c5a8e6f1b2d4c7a9e0f3b5d8c1a   # the commit reviewed; the next re-run passes it as --since-reviewed-head
# reviewed_since: 9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b   # on a re-run: the commit its diff started from
# follows_run_log_uuid: 01a21f90-0c1d-7e2f-8a3b-4c5d6e7f8a9b      # every run after the branch's first: the run log before it
# whole_rerun_reason: "rebased onto main"                          # only on a whole run that follows another
lint:
  findings: {REGISTRY_SYNC: 1}           # by check ID, before fixes
guardrails:
  ran: [standards-conformance]
  not_applicable: [versioning-semantics]
  # not_blocking: [hidden-choice]       # those of ran run beside a signed Change in a signing trial; only when any were
catches:                                 # findings that led to a change, one line each
  - {by: standards-conformance, class: violation, note: "a backlog item without a trigger"}
cost:                                    # when measured; omit otherwise
  agent_runs: 1
  approximate_tokens: 41250
  wall_seconds: 95
  domain: kernel                         # with --phases: the engine's slug, or kernel
  phases:                                # with --phases; each holds fresh_tokens, cache_read_tokens, requests
    first_pass: {fresh_tokens: 180000, cache_read_tokens: 2400000, requests: 140}
    guardrails: {fresh_tokens: 95000, cache_read_tokens: 1900000, requests: 60}
    rework: {fresh_tokens: 30000, cache_read_tokens: 500000, requests: 25}
```

## Findings

Every reviewer reports in the shape `pattern:review-findings` states: numbered findings, each with its location, its verdict class and the correction required, then a coverage note. `violation` and `escalation` findings are fixed or waived by the ratifier before the pull request opens; `pending-approval` is listed and keeps the item out of force until ratified; `advisory` never blocks. A run that did not cover the final diff with lint and every selected, applicable guardrail is reported as partial, never as a pass.
