---
registry_uuid: 6c5228e7-71f3-48f6-a6c5-789e8c8e7e25
registry_slug: battery-modes
title: "Battery Modes"
document_schema_version: 2
standing: active
governed_by:
  - {document_kind: decision, document_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f, document_title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent"}
  - {document_kind: guideline, document_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, document_title: "Review Battery"}
---

# Battery Modes

How a review-battery run answers its guardrails: `default_mode` in `.engine-review.yaml`, or the mode passed to the `review-battery` skill (`guideline:review-battery` § Battery Modes; why there are three: `decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates`).

| Value | Meaning |
| --- | --- |
| `agentic` | Every selected guardrail runs as its agents |
| `hybrid` | `engine-review run-hybrid` runs the hybrid guardrails first; each such guardrail's agent adjudicates only what they could not settle, and every other guardrail runs as its agents |
| `shadow` | Both: the agents run every guardrail, the hybrid guardrails run beside them, and `engine-review compare` sets the two side by side. Only the agents' findings gate the pull request |
