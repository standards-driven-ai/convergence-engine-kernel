---
guardrail_uuid: c8edda0d-c4a6-4d08-b6ec-b7b86411f25e
guardrail_slug: standards-conformance
title: "Standards Conformance"
record_schema_version: 1
standing: active
review_pass: checklist
enforces:
  - {record_kind: guideline, record_uuid: caa73328-4f82-42eb-a609-68ee87951f18, record_title: "Repository Routing"}
---

# Standards Conformance

Does each new or changed file follow its record kind, its template and the repository's conventions?

## Checklist

- A record's header and sections follow its kind (`artifact-types/registry.md`). Lint checks the shape; the review checks what lint cannot: that the content suits the kind (a Decision rules, weighs options and states consequences; a backlog item can be resumed from its Context to Resume; a guardrail asks one decidable question).
- The change sits in the repository that owns it (`guideline:repository-routing` § Where a Change Belongs) and in the right place within it (the repository's `CLAUDE.md` working agreements).
- Records were created by the tools (`engine-record`), never with a typed UUID.
- Every new name (record, slug, file, field, value, command, section, function) says what it holds or does, precisely and concisely; a convention applied to some names and not to others is a finding.
- Code follows the repository's Python conventions (its `CLAUDE.md` and `pyproject.toml`), and new behaviour has positive and negative tests.

## Findings

Per `pattern:review-findings`. A departure is `violation`; a fit the standards do not settle is `escalation`.
