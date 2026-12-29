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
- **A changed Decision holds no passage it loses nothing without** (`guideline:writing-records` § Decisions, 7). Remove each passage in thought: if the Decision keeps its purpose, its clarity, its Rationale, its chosen option, its options, the weighing between them and each option's advantages and disadvantages, the passage is noise. What was turned over on the way to the ruling with no bearing on it is the usual case.

## Findings

Per `pattern:review-findings`. Findings are `advisory`, except two that are `violation`: the root `CLAUDE.md` growing with content that belongs elsewhere, and a passage in a changed Decision that the removal test finds to be noise, named with the passage.
