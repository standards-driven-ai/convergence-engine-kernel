---
guardrail_uuid: 308708dc-a816-4efe-95c2-7a16070cb644
guardrail_slug: token-efficiency
title: "Token Efficiency"
record_schema_version: 1
standing: active
review_pass: checklist
---

# Token Efficiency

Is the content at the right altitude, in the right file, without bloat?

## Checklist

- No preamble, recap or padding.
- Content an agent rarely needs is not placed in files every session loads (the root `CLAUDE.md`, index registries).
- Indexes stay thin: one line per entry.

## Findings

Per `pattern:review-findings`. Findings are `advisory`, unless the root `CLAUDE.md` grows with content that belongs elsewhere (`violation`).
