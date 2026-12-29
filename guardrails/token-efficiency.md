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
- **A changed Decision holds no passage it loses nothing without** (`guideline:writing-records` § Decisions, 7). Judge each passage by what it does, wherever it sits, under an option, in the Rationale or in the Decision section alike: a passage that records how a view was formed or an act already done, and bears on nothing in the ruling, is noise. Remove each passage in thought: if the Decision keeps its purpose, its clarity, its ruling, every reason for or against an option and the weighing between them, the passage is noise. Evidence a reason rests on, such as a trial result or a measurement, bears on the decision and is never noise.

## Findings

Per `pattern:review-findings`. Findings are `advisory`, except two that are `violation`: the root `CLAUDE.md` growing with content that belongs elsewhere, and a passage in a changed Decision that the removal test finds to be noise, named with the passage.
