---
decision_uuid: 82684563-8cfe-4ceb-8eaa-b7d4e4fe1d30
decision_slug: 2026-12-07-guardrails-cost-is-measured-by-phase-from-the-session-transcript
title: "What guardrails cost is measured by phase, from the session's own transcript, and reported per domain across runs"
record_schema_version: 1
scope: repository
decided_on: 2026-12-07
concerns: [efficiency, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, record_title: "Measurement that costs tokens or time is an advanced opt-in"}
  - {record_kind: decision, record_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, record_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# What guardrails cost is measured by phase, from the session's own transcript, and reported per domain across runs

## Challenge Statement

Presenting what guardrails cost needs accurate figures: the typical increase they add and its range, for the guardrails themselves and for the rework they lead to, split by domain, since some domains may cost more to review, with a small graph, headline numbers and the number of runs behind them. Until now `report-costs` read only the review agents' transcripts. It said nothing about what the work cost without guardrails, counted the re-run of a guardrail after a fix with the guardrails and the fix itself nowhere, named no domain, and nothing read run logs across runs. Of one engine's thirteen run logs, twelve were measured and only the latest two split fresh from cached tokens.

## Decision

1. **Three phases.** A measured run's `cost` block carries `phases`: `first_pass`, `guardrails` and `rework`, each with `fresh_tokens`, `cache_read_tokens` and `requests`, and `domain`, the engine's slug or `kernel`. `engine-lint` checks their shape (`RUN_LOG`).
2. **The main session is read.** Its own requests come from its transcript, usage only, never content, and fall in a phase by their time. A review agent's run always counts under guardrails; any other agent falls by its start.
3. **Markers default from the review agents.** Guardrails begin when the first review agent starts; rework begins when the last agent of that first wave finishes, the wave being every review agent started before any finished. A session may give each marker, and gives the start of the work when the session did other work first.
4. **Increases are ratios to the first pass in the same run.** `engine-review cost-trends` reads the run logs of the repositories given and reports, per domain, the median, lowest and highest increase from guardrails and from rework, with the run count, for fresh and for cached tokens, plus a sentence per domain and an optional SVG. A log without phases is counted apart, never estimated.
5. **Measuring stays opt-in**, under the member's measurement switch, as every measure is.

How a session records it: `guideline:review-battery` § Costs.

## Rationale

A guardrail's cost is only meaningful beside what the work cost without it, and only complete when the rework it causes is counted, so the split follows those three parts of the work. The main session's transcript is the only record of the first pass and the rework; reading its usage figures, which the opt-in to cost tracking already covers, reveals nothing of what was said. Placing requests by time needs markers, and the review agents give two that need no one's attention: the battery's start and the end of its first pass. Re-runs after fixes are still guardrail work, so they count there whatever their time. Ratios within a run cancel out the size of the work, which differs far more between runs than the share guardrails take, so medians of ratios compare runs of any size; the range and count say how much to trust them. Counting older logs apart keeps the figures honest while measured runs accumulate.

**When to revisit:** when the harness's transcript layout changes (the counts come back empty); when the first-wave marker often misplaces rework, for example when a battery is started in two waves; when a domain has enough runs that a distribution says more than a median and a range.

## Options Considered

### Phases by time from the session transcript, review agents always under guardrails (chosen)

**Advantages**

- Covers all three phases the figures need, from data the harness already writes.
- Needs no marker in ordinary use, and any marker can be given when the defaults do not fit.

**Disadvantages**

- The main session's tokens while the guardrails run are counted as guardrails, though some are spent waiting on agents.
- Edits made between two waves of a battery started in parts count as guardrails.

### Mark phases by commits

**Advantages**

- A commit is an exact, durable boundary.

**Disadvantages**

- Sessions commit as they go, so the first pass and the rework both span many commits, and no commit marks the battery's start.

### Report absolute tokens per phase

**Advantages**

- Simpler to read for one run.

**Disadvantages**

- A large change and a small one cannot be compared, so the median says nothing about what guardrails typically add.

### Estimate phases for older logs from their totals

**Advantages**

- Figures at once, from the thirteen existing logs.

**Disadvantages**

- The figures would rest on a guess about how the total divides, which is the question being measured.

## Consequences

- `backlog:check-token-costs-across-runs` is resolved; figures appear as measured runs with phases are logged.
- The review battery skill asks for phases when a run is measured.
- Engines that log runs with `--phases` join the per-domain report as soon as their repositories are passed to `cost-trends`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
