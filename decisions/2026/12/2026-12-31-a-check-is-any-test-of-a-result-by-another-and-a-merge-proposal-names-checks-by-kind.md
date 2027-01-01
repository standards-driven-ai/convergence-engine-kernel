---
decision_uuid: e0bb9c10-c51c-4eb8-b09e-5704abc2bb15
decision_slug: 2026-12-31-a-check-is-any-test-of-a-result-by-another-and-a-merge-proposal-names-checks-by-kind
title: "A check is any test of a result by another, of four kinds, and a merge proposal names its checks by kind"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [vocabulary, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: 33621a65-1e50-4cb4-aa01-01ae28733608, document_title: "Guardrails are rule-based, closed-question or model-run, never the drafter's own; posture replaces stance", section: Decision}
---

# A check is any test of a result by another, of four kinds, and a merge proposal names its checks by kind

## Challenge Statement

`decision:2026-12-02-guardrails-are-rule-based-closed-question-or-model-run-and-posture-replaces-stance` made "check" name only one lint check or one closed question inside a guardrail, and made a rule-based check one lint check. Since then the kernel and its engines rely on other programs as evidence a change is sound: the test suite, the type checkers, the formatter, each run by its own task. They are checks in every sense a reader gives the word, yet the kernel's terms left them unnamed, and a member's own statement that a change is sound (a signed Change, a ratification) had no place among the checks at all. A merge proposal therefore could not say, in the kernel's words, which checks a change passed: it listed lint and the guardrails' findings and left the rest unstated.

## Decision

1. **"Check" is the umbrella term**: work that tests a result, done by something other than the agent that drafted it. Every check is one of four kinds, defined in `registry:terms`:
   - **rule-based**: any program, such as lint, the tests or the type checkers, each named by the task that runs it and its version;
   - **closed-question**: a model asked closed questions with fixed answers;
   - **model-run**: any other check a model runs;
   - **attested**: a member's statement, signed or stated, that the result meets what it claims.
   A guardrail is still the named review unit; a guardrail runs checks of one or more kinds, and a lint check is one rule-based check.
2. **A merge proposal names its checks by these kinds.** The pull request description's summary of the review battery lists, under each kind, the checks that ran and their outcome: each program by its task and version, each guardrail by its slug, each member's statement by what it covers (`guideline:review-battery` § Naming the Checks).
3. The 2026-12-02 Decision's ruling on guardrails, posture and the rule that the drafting model's test of its own draft is no check stand; only its narrowing of "check" and of rule-based checks is revised.

## Rationale

A term is worth having when it names what a reader must tell apart. Narrowing "check" to one lint check left the tests and the type checkers without a name in the kernel's own vocabulary, though they are the checks most changes lean on, and it made "check" mean less in the kernel than it does to everyone else. The umbrella keeps the word's everyday meaning and the four kinds say how each check is run, which is what a reader weighing the evidence needs: a program gives the same answer every time; a closed question bounds a model's answer; a model-run check is the least bounded; a member's statement is evidence of a different kind, someone accountable saying so. Naming a program by its task and version lets a reader rerun exactly the check that passed.

A merge proposal is where a member decides whether to merge, so it is where the kinds matter: a proposal that says only "checks passed" hides whether the evidence was a program, a model or a person.

**When to revisit:** when a check is found that fits none of the four kinds.

## Options Considered

### Check as the umbrella, with four kinds (chosen)

**Advantages**

- The word keeps its everyday meaning, and the tests, the type checkers and members' statements are named.
- A merge proposal can state the evidence by how it was produced.

**Disadvantages**

- The 2026-12-02 Decision's narrower sense is revised, and the texts that used it change.

### Keep "check" for one lint check or one closed question

**Advantages**

- No revision.

**Disadvantages**

- The tests, the type checkers and members' statements stay unnamed, and merge proposals cannot say which evidence a change passed.

## Consequences

- `registry:terms` rows `check`, `rule-based-check`, `closed-question-check` and `model-run-check` say what this Decision rules, and a row `attested-check` is added.
- `guideline:review-battery` and the `review-battery` skill name the checks by kind in the report and the description.
- A lint check is still called a check in lint's output; it is one rule-based check.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
