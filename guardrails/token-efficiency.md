---
guardrail_uuid: 308708dc-a816-4efe-95c2-7a16070cb644
guardrail_slug: token-efficiency
title: "Token Efficiency"
record_schema_version: 2
standing: active
review_pass: checklist
---

# Token Efficiency

Is the content at the right altitude, in the right file, without bloat?

## Checklist

- No preamble, recap or padding.
- Content an agent rarely needs is not placed in files every session loads (the root `CLAUDE.md`, index registries).
- Indexes stay thin: one line per entry.
- **A changed Decision holds no passage it loses nothing without** (`guideline:writing-records` § Decisions, 7). Judge each passage by what it does, wherever it sits, under an option, in the Rationale or in the Decision section alike. Remove each passage in thought: if the Decision keeps its purpose, its clarity, its ruling, every reason for or against an option and the weighing between them, the passage is noise. Evidence a reason rests on, such as a trial result or a measurement, is never noise.
  - **History is cut**: a passage that records how a view was formed or an act already done, and bears on nothing in the ruling, and an instruction for a one-time act already done, even in the Decision section.
  - **Nothing is restated.** Each section builds on the ones before it and repeats none in full; detail sits in the section its type belongs to, save context a reader needs first; an earlier section, such as the Challenge Statement, may name a point it does not spell out, and spells out detail only where that is its role.
  - **A cut leaves no dangling reference**: a sentence a later name or heading refers back to is kept, or rewritten so the reference still finds what it names.

## Findings

Per `pattern:review-findings`. Findings are `advisory`, except two that are `violation`: the root `CLAUDE.md` growing with content that belongs elsewhere, and a passage in a changed Decision that the removal test finds to be noise, history and restatement included, named with the passage.
