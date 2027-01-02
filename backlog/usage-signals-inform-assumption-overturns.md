---
backlog_item_uuid: 088f9703-dda3-4431-99d7-886ee510960f
backlog_item_slug: usage-signals-inform-assumption-overturns
title: "Usage, feedback and metrics inform whether to ask before overturning an Assumption, and agents later run experiments under learned standards"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-28
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 945d12dd-eac2-4201-bdf7-7b4642cb93d1, document_title: "Engine Lead", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "Assumptions and the asks before overturning one are built and in use, and a repository has a source of usage, feedback or metric signals"
concerns: [decision-records, session-conduct]
cites_guidelines:
  - {document_kind: guideline, document_uuid: aeae9424-3d8c-472d-9b4b-d91c83391e5c, document_title: "Assumptions, Objections and Waivers"}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 5ae25f4f-5710-4805-9d4e-3bae949c3e83, document_title: "Where a request is silent, an agent asks or records an assumption by the group's preference, and a recorded assumption reaches a person"}
---

# Usage, feedback and metrics inform whether to ask before overturning an Assumption, and agents later run experiments under learned standards

## What

Two steps, the second after the first.

1. **Signals inform the ask.** Before an agent overturns an Assumption, it reads what the repository's signals say about the choice the Assumption made: metrics, customer feedback, and usage, meaning whether people depend on the feature, like it or dislike it. It weighs them in deciding whether to ask a person first or go ahead. An Assumption about user experience that people now depend on, or say they like, is asked about before it is overturned; one nobody uses, or that people dislike, may need no ask.
2. **Agents run experiments.** Later, agents run A/B tests and similar experiments on their own, without a person, under standards built from what the signals and earlier experiments taught: which questions may be tested without asking, how large a share of users an arm may reach, how long it runs, and what result concludes it.

## Why It Matters

- Overturning a choice people have come to depend on breaks their work, and an agent that cannot see usage cannot tell such a choice from one nobody noticed. User experience is where this matters most, since its Assumptions are judgments about people's preferences that only their behavior settles.
- Asking about every overturn costs a person's attention on choices the signals already settle; asking about none overturns what people rely on. Signals let the ask go where it is needed.
- Experiments settle a user-experience question with evidence rather than an agent's guess, and running them under standards lets that happen without a person in each one.

## Context to Resume

Found during: The maintainer's request, 2026-12-28.

- From the maintainer's request 01a27cc1-6a21-72aa-b14b-cdf3a0253245.
- What exists on the kernel's main: an Assumption records a gap filled without its owner, and is overruled when a later Decision or standard lists it in `retires` or `supersedes` (`guideline:assumptions-objections-and-waivers` § Assumptions, rule 6). Whether an agent asks before overturning one is not yet built; `backlog:a-recorded-assumption-reaches-a-person` covers asking or recording by the group's preference, and this backlog item builds on it.
- Experiments: `guideline:versioning` § Variants settles the form of an A/B test's arms in records and code (a feature flag keyed by the variant's UUID for running software), with the renderer and its checks built at the first real test. Automatic experiments would use that form.
- Measurement in the kernel is opt-in (`decision:2026-11-26-measurement-is-an-advanced-opt-in`); a repository's signals would be too.
- Open questions: where signals come from and how a repository declares its source (vendor-neutral, so a source can be replaced); how a signal is cited, so the reason for asking or not asking can be checked later; and how feedback that carries personal data is reduced before it reaches a record, since no personal data enters the kernel, an engine or the standards repository.

## Intended Shape

- A repository can declare a source of usage, feedback and metric signals. Before overturning an Assumption, an agent reads the signals bearing on it and records, citing them, whether it asked first and why.
- The group's settings say how much the signals may decide: for example, always ask for user-experience Assumptions with any recorded use, never without signals.
- Later, standards for automatic experiments: which questions an agent may test without asking, the limits on reach and duration, and what concludes a test, built from what earlier signals and experiments taught, with each experiment recorded as a variant (`guideline:versioning` § Variants).
