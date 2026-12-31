---
registry_uuid: cbe20e82-e639-47a3-8fcb-4a6d6a42b3ee
registry_slug: review-passes
title: "Review Passes"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
  - {document_kind: guideline, document_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, document_title: "Review Battery"}
---

# Review Passes

How a guardrail's reviewers see the change: a guardrail's `review_pass` field, from which `engine-review write-reviewers` writes its agent definitions (`guideline:review-battery` § Agent Definitions; why: `decision:2026-11-27-the-review-battery-is-a-kernel-tool`).

| Value | Meaning |
| --- | --- |
| `checklist` | One reviewer reads the review context and applies the guardrail's checklist |
| `blind-reading` | Two readers, each on a different model, explain the diff alone, with no intent, description or context; the session compares their explanations with the intent |
