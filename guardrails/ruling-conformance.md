---
guardrail_uuid: 2c0d51a4-de8f-4b11-889c-af78319d8e52
guardrail_slug: ruling-conformance
title: "Ruling Conformance"
document_schema_version: 3
standing: active
review_pass: checklist
---

# Ruling Conformance

Does the change conform to every Decision in force, and to the guidelines those Decisions back?

## Checklist

- The change follows every Decision in force that it touches (`decisions/registry.md`), directive and weighed alike, and every rule in the guidelines those Decisions back; a later Decision wins over an earlier one it supersedes or revises.
- A departure from a Decision or a guideline rule is made only by a new or superseding Decision in the same change, with the guideline line it backs changed to match.
- A ruling the change records is a Decision in the repository that owns its subject, declaring its form, with its standing rule written as a line in the guideline for its subject; a rule stated only in a Decision, or only in a guideline with no Decision behind it, is a finding.
- A ratified Decision the change edits either keeps its mark for a correction, one that changes no ruling, made under a Change covering it as `corrected` with the commit named in the mark's `corrected_in`, or has its mark removed, under a Change covering it as `altered`, to be ratified again over its new text (`guideline:members-and-grants` § Ratifying a Record, 4). An edit recorded as a correction that changes what the Decision rules is a `violation`.
- Forbidden terms the lint configuration lists are lint's to check; the review checks only what lint cannot (a ruled-out idea expressed in other words).

## Findings

Per `pattern:review-findings`. A departure without a superseding Decision is `violation`.
