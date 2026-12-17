---
guardrail_uuid: $guardrail_uuid
guardrail_slug: $guardrail_slug
title: $title_yaml
record_schema_version: 2
standing: active
review_pass: $review_pass
# Template guidance, never copied into a record: engine-record drops every line starting `#` here, and lint flags any left (TEMPLATE_GUIDANCE). Add a field below only when the record uses it.
# unsigned_changes_only: true   gates only unsigned Changes; beside a signed one only during a signing trial, never blocking
# governed_by: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   what governs this guardrail alone, never its kind's governed_by
# enforces: [{record_kind: guideline, record_uuid: <…>, record_title: "<…>"}]   the standards whose rules the checklist checks
# mechanism: [src/<…>.py]   repository paths that carry the guardrail out beyond its checklist
# cites_decisions: [{record_kind: decision, record_uuid: <…>, record_title: "<…>"}]   Decisions cited without changing them
---

# $title

{The one narrow question this guardrail answers, decidable against written standards or deterministic artifacts.}

## Checklist

- {One check per line, each naming the standard or artifact it is decided against.}

## Findings

{Which verdict class each kind of departure takes (pattern:review-findings § Verdict Classes).}
