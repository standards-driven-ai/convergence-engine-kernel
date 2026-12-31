---
guardrail_uuid: a0692a15-3187-404b-a228-43c17818ad63
guardrail_slug: ratification-backing
title: "Ratification Backing"
document_schema_version: 3
standing: active
review_pass: checklist
---

# Ratification Backing

Does every item marked ratified or approved name what ratified it?

## Checklist

- Every member's mark (a document's `ratified`, or a permission in a configuration) carries what `artifact-types/registry.md` § Decision requires of it; lint checks the shape, the review checks that the source exists and says the item was ratified.
- Prose that calls something approved, ruled or agreed names the ruling (a dated ruling, a pull request, a Decision); nothing is marked ratified by the session that wrote it.

## Findings

Per `pattern:review-findings`. Missing backing is `violation`; content awaiting a ratification only a person can give is `pending-approval`.
