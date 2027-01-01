---
decision_uuid: b499ba2b-011d-4832-8c2a-deb83085e136
decision_slug: 2026-11-27-the-blind-readers-run-on-haiku-and-sonnet
title: "The two blind readers run on two different pinned models, and may run headless"
record_schema_version: 1
scope: repository
decided_on: 2026-11-27
concerns: [guardrails, efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: guardrail, record_uuid: 5097d03f-2e07-49fc-a253-dc5d1fb7f184, record_title: "Explain-Back"}
related_paths: [configuration-defaults/review.yaml]
---

# The two blind readers run on two different pinned models, and may run headless

## Challenge Statement

`guardrail:explain-back` has two blind readers, each on a different model, explain a diff without its stated intent. Which two models they run on sets both what the guardrail can catch and what every review battery costs, and the guardrail runs in every battery.

## Decision

The kernel pairs two smaller models: reader A on `claude-haiku-5-5`, reader B on `claude-sonnet-5-5`. A model that will do downstream processing of a kind of change should also show, as a reader, that it understands that kind. The pair is stated in `guardrail:explain-back` § Checklist and pinned in the kernel's `configuration-defaults/review.yaml` (`review.agent_models.by_agent`); an engine may choose its own.

The blind readers are the one exception to running no model headless: a session may run each reader headless, given only the file holding the diff and the one line of instruction, with everything it needs to explain the diff in that file. Every other agent still runs as a subagent of the interactive session.

## Rationale

The readers are there to test whether a change is written clearly enough to be understood without its intent, and a clarity test is set by its weakest capable reader. If two smaller models read a change correctly, a larger model will too, so the pair sets a floor on how clearly a change is written, and does it at lower cost than a pair that includes a larger model, on a guardrail that runs in every battery. The same reading also tells something about the models themselves: a model that cannot explain a kind of change should not be trusted to process that kind downstream, so the smaller models earn that work by reading well here.

The pair with Opus would read subtle changes better, but the floor runs one way only: a correct reading by the larger model shows that the larger model understood the change, not that a smaller one would, and it costs more on every run.

A reader is blind only if it is given the diff and nothing else. A headless run starts from exactly what it is handed, so it is the surest way to give a reader no description, no intent and no session context. The reasons for running no model headless are that a headless run cannot ask a person and a harness may skip hooks in one; a blind reader asks no one and changes nothing, so neither reason applies to it. Its task file must carry all it needs, because nothing else reaches it.

**When to revisit:** when the readers miss a misreading a larger model would have caught, or when model prices or capabilities change the trade-off.

## Options Considered

### Haiku and Sonnet (chosen)

Reader A on `claude-haiku-5-5`, reader B on `claude-sonnet-5-5`.

**Advantages**

- Lower cost on every battery run, since neither reader is the largest model: Opus is priced above Sonnet and Haiku (Anthropic, "Pricing" § Model pricing, https://platform.claude.com/docs/en/about-claude/pricing, read 2026-12-08).
- A change both smaller models read correctly is clear enough for a larger one, so the pair sets a floor on clarity rather than testing it against the most forgiving reader.
- Shows whether the smaller models understand a kind of change, which is what must be known before they do downstream processing of that kind.
- The two readers remain different models, so their agreement is not one model's reading counted twice.

**Disadvantages**

- A subtle change may be misread by both, raising findings a larger model would not, which costs a fix or a waiver.

### Haiku and Opus

One reader on the smallest model and one on the largest.

**Advantages**

- One reader with the strongest reading, so fewer findings come from a reader's limits rather than the change's wording.

**Disadvantages**

- Costs more on every run, on a guardrail that runs in every battery.
- A correct reading by the larger model does not show that a smaller one would understand the change, so it sets no floor for the smaller models that may process it downstream.

### Blind readers may run headless (chosen)

A session may run each blind reader headless, given only the diff file and its one line of instruction; every other agent stays a subagent of the session.

**Advantages**

- A headless run starts from what it is handed, so a reader cannot see the session's intent, description or earlier turns.
- A blind reader neither asks a person nor changes a file, so the reasons for running no model headless do not apply to it.

**Disadvantages**

- A second way to run an agent, which each harness's adapter must support for the readers.
- The task file must carry everything the reader needs, since nothing else reaches it.

### Blind readers run only as subagents

Every agent, blind readers included, runs as a subagent of the interactive session.

**Advantages**

- One way to run every agent, in every harness.

**Disadvantages**

- A harness may hand a subagent some of the session's context, so a reader's blindness rests on the harness rather than on what the reader is given.

## Consequences

- `guideline:review-battery` § Session Agents and `guideline:harness-support` state the exception; how blind readers run headless on harnesses other than Claude Code is `backlog:blind-readers-on-other-harnesses`.
- `guardrail:explain-back` § Checklist and the kernel's `configuration-defaults/review.yaml` name the pair; an engine may choose its own in its `.engine-configuration/engine-managed/review.yaml`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
