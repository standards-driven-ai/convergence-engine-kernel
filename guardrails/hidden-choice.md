---
guardrail_uuid: 858a7878-9979-4474-927f-dd6ae620d901
guardrail_slug: hidden-choice
title: "Hidden Choice"
document_schema_version: 3
standing: active
review_pass: checklist
unsigned_changes_only: true
mechanism: [src/convergence_engine_kernel/review/hybrid/hidden_choice.py]
---

# Hidden Choice

Does the change make a choice that belongs to a person, and leave it unrecorded, instead of carrying out what the standards, the rulings or the request already settle?

## Checklist

- **What is reviewed.** The change, its Change records (`changes/`) with the Assumptions each lists in `relies_on_assumptions` (`assumptions/`), and the description of what was asked: the reviewed diff and the draft pull request description beside the Change records.
- **When it runs.** On every Change nobody signs, its findings gating the merge: one with files whose own setting requires no signature (`change_signer`, resolved for each file by its deepest directory that sets it) and that carries none. A person who signs a Change sees its choices, and nobody saw those of an unsigned one, so a Change a member signs skips it. During a signing trial (`signing_trial` in `.engine-review.yaml`) it also runs beside each signed Change, its findings recorded and never blocking (`decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned`).
- **Is it worth running.** It is measured like every other guardrail: its verdicts, and whether a verdict changed the change (the run log's `catches`), are recorded. If it never changes a change, it is proposed for disabling (`decision:2026-11-27-a-guardrail-may-run-only-where-changes-are-unsigned`). Whether it adds value is reviewed on 2026-12-22 and again on 2027-01-05.
- **Find each choice.** Every place where the change picks one way among several that would each satisfy the request: a value or default with consequences (a limit, a threshold, a retention period, a price), a policy (what happens on failure, who may do what, what is public), a scope (what is included or left out), a dependency or service, a new vocabulary value, or a change to an existing default.
- **Trace each to what settles it.** A choice is settled when a standard, a ratified Decision or ruling, the repository's own established convention, or the request itself (the description quoting or citing the person's direction) leaves only one reasonable way. The test: two independent agents, given the same request and the same standards, would have made the same choice.
- **A choice is hidden when** nothing settles it, it is a choice a person owns (policy, scope, a trade-off, a value with consequences, anything the standards reserve to a ratifier), and the change neither records it, as a draft Decision or as an Assumption its Change relies on, nor names it in the description as awaiting a ruling.
- **Not a hidden choice:** a mechanical consequence of a settled standard; wording and names within the repository's conventions; a refactor or fix that changes no behaviour a person relies on; a choice the description says the person directed; a choice recorded in a draft Decision the change adds (whose ratification `guardrail:ratification-backing` checks); a choice recorded as an Assumption its Change relies on, whose gap and alternatives are filled in (`guideline:assumptions-objections-and-waivers` § Assumptions).

## Findings

Per `pattern:review-findings`. Each hidden choice is `escalation`: name the choice and where it is made, the other ways an independent agent could reasonably have chosen, who owns the answer, and the record to write (a draft Decision, or an Assumption the Change relies on). A choice the description names as awaiting a ruling is not a finding.
