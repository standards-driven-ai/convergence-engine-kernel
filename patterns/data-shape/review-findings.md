---
pattern_uuid: e0ac8f35-7ad8-4b03-8067-49ae1f62913c
pattern_slug: review-findings
title: "Review Findings"
record_schema_version: 2
scope: repository
standing: active
pattern_type: data-shape
related_paths: [src/convergence_engine_kernel/review/battery.py]
---

# Review Findings

## Applies To

What a review-battery reviewer reports: every guardrail's agent ends with findings in this shape, and the battery's report, its gate and the run log read them. `engine-review write-reviewers` copies § Shape into every reviewer's definition, so a reviewer needs no other file. How the battery runs: `guideline:review-battery`. Why: `decision:2026-11-27-the-review-battery-is-a-kernel-tool`.

## Shape

Findings are a numbered list. Each carries its location (`file:line`, or file and section for a new file), its verdict class, and the correction required. A reviewer with nothing to report says `No findings.`

### Verdict Classes

- **`violation`:** a breach of a rule, a ruling or a guideline. Fixed, or explicitly waived by the ratifier, before the pull request merges.
- **`escalation`:** a question the reviewer cannot answer from the standards. It names the question, who must answer it, and the owners the reviewer checked and found silent. A question an existing owner answers is a `violation` for under-research, not an escalation. Resolved or waived before the pull request merges.
- **`pending-approval`:** content awaiting a ratification only a person can give. It does not block the pull request; it is listed there and keeps the item out of force until ratified.
- **`advisory`:** worth addressing; never blocks.

A report counts each class separately; they are never summed into one number.

### Coverage

Each reviewer closes with a coverage note: the files it read completely, the files it skimmed or sampled, and the files it left unread. A run that did not cover the final diff with lint and every selected, applicable guardrail is reported as partial, never as a pass.

## Example

```markdown
1. `guidelines/configuration.md:25`, `violation`: the paragraph names `change_sign_off`, which was renamed `change_signer`; use the new key.
2. `decisions/2026-12-08-example.md` § Options Considered, `escalation`: whether a module may declare a pattern type the kernel already lists; `guideline:record-kind-standard` and `registry:pattern-types` are silent; the ratifier decides.

Coverage: read completely `guidelines/configuration.md`, `decisions/2026-12-08-example.md`; skimmed the review context's lint output; left unread nothing.
```

## Conformance Question

> Is this a numbered list of findings, or exactly `No findings.`, where each finding gives its location, one verdict class from § Verdict Classes and the correction required, followed by a coverage note naming the files read completely, skimmed and left unread? Answer yes or no.
