---
decision_uuid: 9b771267-5af7-4ce4-87c2-694d34d3cbe0
decision_slug: 2026-11-25-usage-costs-are-measured-by-a-tool-that-separates-fresh-from-cached-tokens
title: "Usage costs are measured by a fast tool, never by agents reading transcripts, and fresh tokens are kept apart from cached ones"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
---

# Usage costs are measured by a fast tool, never by agents reading transcripts, and fresh tokens are kept apart from cached ones

## Challenge Statement

Members want to know what work costs: per run, per check, per round of rework, so that the cost of checks and of the rework they lead to can be presented accurately. Agents could read session transcripts to work it out, but reading a long session, compacted many times, spends far more tokens than the answer is worth, and doing it again for every figure multiplies the waste. A count that mixes fresh and cached tokens misstates the cost, since cached tokens are priced differently. A tool that infers caching, pricing or compaction can also be wrong without anyone noticing.

## Decision

- Costs are measured by a fast program, never by agents reading transcripts.
- The program accounts for prompt caching, model pricing and compaction.
- Fresh tokens and cached tokens are reported separately.
- Records state their cache use where the tool records them, so a bug in inference cannot pass as a fact.

How the battery's cost report is produced: `guideline:review-battery` § Costs.

## Rationale

The figure is only worth having if it is cheap to get and right. Having agents read transcripts to price them fails the first test: it spends tokens merely to count tokens, and an agent's estimate varies from run to run. A program fails neither: it reads a transcript in a fraction of the time, at no token cost, and gives the same answer each time. Being right is the harder half. A session uses prompt caching heavily and is compacted along the way, and models are priced differently, so a program has to account for all three; and because fresh and cached tokens are priced differently, a total that mixes them misstates what was spent. Inference about when something was cached can be wrong, so records state their cache use where the tool records it, keeping a later figure checkable rather than trusted. The tool depends on the transcript holding what it needs, which is its main assumption.

**When to revisit:** when a harness exposes exact costs itself, or when the transcript no longer holds what the tool needs.

## Options Considered

### A program, fresh and cached apart (chosen)

**Advantages**

- Fast and costs no tokens, so costs can be measured as often as they are wanted.
- Repeatable: the same transcript gives the same figure.
- Accurate where agents cannot be: it accounts for caching, model pricing and compaction, and keeps fresh and cached tokens apart because they are priced differently (Anthropic, "Pricing" § Model pricing, https://platform.claude.com/docs/en/about-claude/pricing, read 2026-12-08).
- Records that state their cache use let a later reader check a figure instead of trusting the tool's inference.

**Disadvantages**

- Depends on the transcript format and on the transcript holding everything needed, either of which may change.
- A bug in the tool's inference could misstate costs until records that state cache use expose it.

### Agents read transcripts and estimate

**Advantages**

- No tool to build or maintain.

**Disadvantages**

- An extreme waste of tokens: an agent reads a long transcript merely to determine a price, again for every figure.
- Estimates vary from run to run, so figures cannot be compared.
- An agent is no better placed than a program to know what was cached or compacted.

## Consequences

- The review battery's cost report keeps fresh and cached tokens apart; `decision:2026-12-07-guardrails-cost-is-measured-by-phase-from-the-session-transcript` builds on this.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
