---
guardrail_uuid: 1a3a3b44-4cb0-48b7-ae32-c6d6b33f2600
guardrail_slug: versioning-semantics
title: "Versioning Semantics"
document_schema_version: 3
standing: active
review_pass: checklist
enforces:
  - {document_kind: decision, document_uuid: 35d6fff1-5bac-485c-bf4f-b581f36f7e68, document_title: "Later documents supersede, revise, extend or retire earlier ones, and a supersession accounts for every reviser and extender"}
---

# Versioning Semantics

Do versions, pins and supersession match what actually changed?

## Checklist

- A version bump (a package's `version`, an engine's `engine_version`) is in proportion to the change in meaning, once per pull request against its base; a plain correction does not bump.
- A sealed record (a Decision) is changed only to correct a plain error; any other change is a later record that supersedes, revises, extends or retires it (`decision:2026-11-26-later-documents-relate-to-earlier-ones`).
- A moved pin (a kernel commit, a dependency, an action) names what it moves to, and that target meets the repository's supply-chain rules (its `CLAUDE.md`).

## Findings

Per `pattern:review-findings`. A departure is `violation`.
