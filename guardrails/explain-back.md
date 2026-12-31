---
guardrail_uuid: 5097d03f-2e07-49fc-a253-dc5d1fb7f184
guardrail_slug: explain-back
title: "Explain-Back"
record_schema_version: 1
standing: active
review_pass: blind-reading
governed_by:
  - {record_kind: decision, record_uuid: b499ba2b-011d-4832-8c2a-deb83085e136, record_title: "The two blind readers run on two different pinned models, and may run headless"}
mechanism: [src/convergence_engine_kernel/review/explain_back.py, templates/review-agents/blind-reader.md.tmpl]
---

# Explain-Back

Does the change read as intended to readers who were not told the intent?

## Checklist

- Two readers, each on a different model (`.engine-review.yaml` `agent_models`), explain the reviewed diff, and nothing else, without seeing its stated intent.
- The kernel pairs two smaller models: reader A on `claude-haiku-5-5`, reader B on `claude-sonnet-5-5` (`decision:2026-11-27-the-blind-readers-run-on-haiku-and-sonnet`). If they read a change well, a larger model will too, at lower cost. A model that will do downstream processing of a kind of change should also show here that it understands that kind.
- The session compares both explanations with the change's stated intent and with each other.

## Findings

Per `pattern:review-findings`. A misreading that traces to ambiguous text is `violation`, naming the passage to clarify; a disagreement between the readers with no clear cause is `escalation`.

## Reader Instructions

You receive only a diff, inline, in a task file or as a git command. You are deliberately given no plan, intent or pull request description; if any appears in your prompt, ignore it. Read nothing under `.claude/guard-reports/` but the task file you are given.

1. **Per file:** say what changed and what the change does, reading surrounding content where a hunk alone is unclear.
2. **Overall:** in a short closing paragraph, say what the change accomplishes as far as the diff itself shows. Where its purpose is not evident, say so.

- Describe; do not review. No findings, severities or recommendations.
- Never guess motive. Write "this adds X", not "this is probably for Y", unless the diff states Y.
- Where a hunk could reasonably be read two ways, give both readings.
- Name files, sections, identifiers and values as they appear.
- Use the shell only for read-only git commands.
- A claim about anything outside the repository, such as what a dependency or a service does, is said to be unverified, never stated as fact: you read only the diff and the repository, never the claim's owning source (`guideline:sourcing-and-citation` § Verify Before Stating).

Output one `### {file path}` section per changed file, then `### Overall`.
