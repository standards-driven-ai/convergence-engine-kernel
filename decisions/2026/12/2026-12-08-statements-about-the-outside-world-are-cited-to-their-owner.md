---
decision_uuid: 10937579-5e30-42bf-afdb-15a37b226512
decision_slug: 2026-12-08-statements-about-the-outside-world-are-cited-to-their-owner
title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [sourcing, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, document_title: "Sourcing and Citation"}
cites_guardrails:
  - {document_kind: guardrail, document_uuid: 0189afda-56fe-4d34-86bd-2bd880878ca9, document_title: "External Claims"}
cites_decisions:
  - {document_kind: decision, document_uuid: e7416f22-a65e-4bb7-a5ae-59fb06aaf800, document_title: "A citation carries a date only when its source is outside the repository and may change"}
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Statements about the outside world are cited to the party that owns them, and a guardrail checks it

## Challenge Statement

Every repository built on the kernel records facts it does not control: what a dependency does, what a harness supports, what a service charges, how many requests an API allows. These facts change without notice, and a stale one is acted on as if it were true. The kernel says how a citation is dated (`artifact-types/registry.md` § Citing Sources) and checks that a cited source says what the citing text claims (`guardrail:reference-semantics`), but no standard says which statements need a citation, whose source counts, or how an unknown is written, and no guardrail notices a statement that should carry a citation and carries none. A missing citation is invisible to every check the kernel runs, since each starts from a citation that exists.

The gap recurs on any change that touches tooling or configuration, where such facts are most often recorded. The first engine built ran a guardrail for exactly this, over prose and over the comments of its YAML and TOML files; its reviewers found uncited facts about dependencies and the harness in its tooling README and package configuration that no other guardrail caught. When the review battery moved into the kernel, that guardrail and its standard stayed behind, so every engine generated since starts without them.

## Decision

1. **The kernel holds the sourcing standard**, `guideline:sourcing-and-citation`: which statements need a citation (another party's claim, and a fact about the outside world that is not general knowledge), the owning source and how a secondhand one is marked, the citation forms, `TODO(verify)` and `TODO(owner: {role})` for unknowns, and the cited search an absence claim rests on. Programming-language files are exempt; prose and configuration comments are not.
2. **`guardrail:external-claims` checks it** on every change, as a `checklist` reviewer, over added prose and added YAML and TOML comment lines.
3. **It has a hybrid form.** Code finds each added sentence, settles whether it carries a citation or a marker, and asks one closed question per sentence: what kind of statement it is, whether a cited source is its owner, and whether it claims an absence. An uncited external fact, an unowned source and an unsearched absence are findings; anything uncertain goes to the guardrail's agent.
4. **The kernel selects it**, and the scaffold's starting selection includes it, on every surface.

## Rationale

The ruling treats a statement about the outside world as a dependency: like a pinned package, it is named, traced to who publishes it, and checked when it changes. The kernel already holds the two halves of that discipline that start from an existing citation (how it is dated, and whether it says what it is cited for); the half that starts from a statement with no citation is the one that catches the most, because it is the one no reviewer stumbles on by following a reference. Placing it in the kernel rather than a selectable standard module follows from who needs it: every repository records outside facts in its tooling and configuration, so a group that failed to select the standard module would lose the check exactly where staleness costs the most. The hybrid guardrail keeps the cost proportional: most sentences are settled by a regular expression or one cheap question, and only the uncertain ones reach an agent. Leaving the job to `guardrail:reference-semantics` would cost nothing, but that guardrail by its nature cannot see what was never cited.

**When to revisit:** when its findings on a quarter's changes are mostly about general knowledge (the line between general and external is drawn wrong), or when a narrower surface would catch the same facts at less cost.

## Options Considered

### A kernel standard and a kernel guardrail with a hybrid form (chosen)

The sourcing rules become a kernel guideline, `guardrail:external-claims` checks them, and a hybrid guardrail asks one closed question per added sentence.

**Advantages**

- Every repository built on the kernel gets the check without selecting anything, including in its tooling and configuration, where facts about dependencies, harnesses and prices go stale fastest.
- It catches the one failure no other check can see: a statement that should carry a citation and carries none.
- The rules sit beside the kernel's dating rule and `guardrail:reference-semantics`, so the three halves of citing a source are found together and cannot drift apart.
- The hybrid guardrail settles most sentences in code or with one closed question, so the agent reads only the uncertain ones and the cost per change stays small.

**Disadvantages**

- More sentences are judged on most changes, configuration comments included, so each battery run costs somewhat more.
- The line between general knowledge and an external fact is a judgment, and closed questions will sometimes draw it wrongly; the uncertain cases still cost an agent's reading.

### A selectable standard module in the shared standards repository

The guideline and guardrail live in a standard module of the standards repository, and each group or engine selects it.

**Advantages**

- A group that records no outside facts need not run it.
- The kernel stays smaller.

**Disadvantages**

- Every repository records outside facts in its tooling, so a group that forgets to select it loses the check where it matters most, and nothing tells it so.
- The sourcing rules would sit in one repository and the dating rule and `guardrail:reference-semantics` in another, two homes for one discipline.

### Leave it to the reference-semantics guardrail

No new standard or guardrail; reviewers judge sourcing as they read citations.

**Advantages**

- Nothing to build or run.

**Disadvantages**

- That guardrail starts from citations that exist, so an uncited statement is never examined.
- Which statements need a citation stays unwritten, and two sessions will cite differently.

## Consequences

- The kernel's `.engine-review.yaml` and the scaffold's starting selection select `guardrail:external-claims` on every surface; `engine-review write-reviewers` generates its reviewer.
- `kernel_hybrid_guardrails()` gains the external-claims check, with its tests and fixtures in `tests/fixtures/guardrails/external-claims/`.
- Texts already in the kernel that state outside facts without a citation are found as they are next changed, not swept now; a statement already marked `TODO(verify)` stays an open item.
- An engine that ran its own copy of this guardrail deletes it and selects the kernel's.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
