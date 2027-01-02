---
change_uuid: 01a2cc38-0b4d-762c-85d2-bb831eba318d
change_slug: checks-are-named-by-kind
title: "A check is any test of a result by another, of four kinds, and a merge proposal names its checks by kind"
document_schema_version: 2
scope: {scope_kind: repository-wide}
concerns: [vocabulary, guardrails]
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
covers_documents: [{document_uuid: e0bb9c10-c51c-4eb8-b09e-5704abc2bb15, effect: added}, {document_uuid: 423a5a7a-9e59-4f69-81bb-058f8205ff48, effect: altered}, {document_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, effect: altered}]
requested_in: member-request
request_uuid: 01a27cc1-6a21-72aa-b14b-cdf3a0253245
conforms_to:
  - {document_kind: guideline, document_uuid: 3ff180f4-2686-4cca-b749-b1cd4025a2e5, document_title: "Writing Documents", section: "Decisions", version: v4+931cb2}
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-change, ratified_on: 2027-01-01, stated_at: "2027-01-01T20:30:17Z"}
---

# A check is any test of a result by another, of four kinds, and a merge proposal names its checks by kind

## Change

"Check" is the umbrella term for work that tests a result, done by something other than the agent that drafted it, and every check is one of four kinds: rule-based (any program, named by its task and version), closed-question, model-run, and attested (a member's statement), as `decision:2026-12-31-a-check-is-any-test-of-a-result-by-another-and-a-merge-proposal-names-checks-by-kind` rules, revising `decision:2026-12-02-guardrails-are-rule-based-closed-question-or-model-run-and-posture-replaces-stance` § Decision. `registry:terms` rows `check`, `rule-based-check`, `closed-question-check` and `model-run-check` say so, and a row `attested-check` is added. `guideline:review-battery` gains § Naming the Checks, and the `review-battery` skill's report (step 8) and summary (step 13) name each check that ran by its kind; the reviewer files are rendered again.

## Rationale

The maintainer ruled that "check" is the umbrella, with the four kinds, and that a merge proposal names its checks by kind. The Decision gives the reasoning: the tests and the type checkers had no name in the kernel's vocabulary, and a proposal saying only "checks passed" hides whether the evidence was a program, a model or a person. `guideline:writing-documents` § Decisions shaped the Decision, which revises only the earlier Decision's narrowing of "check" and of rule-based checks.

## Consequences

- A merge proposal's guard report lists the checks that ran under each kind, a kind with none saying "none".
- Lint's output still calls one lint check a check; it is one rule-based check.
- Engines render their review-battery skill again at their next pin move to get the new steps.
