---
decision_uuid: 3bc03dca-5a54-426f-ac12-1745e4bc9712
decision_slug: 2026-12-09-agents-verify-every-claim-before-stating-it
title: "Agents verify every claim before stating it"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [sourcing, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {record_kind: decision, record_uuid: 10937579-5e30-42bf-afdb-15a37b226512, record_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it"}
revises:
  - {record_kind: decision, record_uuid: 10937579-5e30-42bf-afdb-15a37b226512, record_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it", section: Decision}
related_records:
  - {record_kind: guideline, record_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, record_title: "Sourcing and Citation"}
  - {record_kind: guardrail, record_uuid: 0189afda-56fe-4d34-86bd-2bd880878ca9, record_title: "External Claims"}
  - {record_kind: guideline, record_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661, record_title: "Session Conduct"}
---

# Agents verify every claim before stating it

## Challenge Statement

`guideline:sourcing-and-citation` named records, guidelines, READMEs, configuration comments and answers to a member, and asked that anything a member will act on be cited; `guardrail:external-claims` reviewed only what is committed. Most of what an agent says is never committed: a report to the maintainer, a hand-back to the agent that called it, a pull request description, a question put to a member. No standard named those, required a claim to be verified before it was stated, or checked any of them, so an agent could pass on a vendor's claim or a fact about the outside world from memory, as fact, and the session receiving it would act on it; when the claim was wrong, the work built on it would have to be redone. The same gap reaches every engine, since every engine's sessions report and ask in the same way, and none of them inherits a rule the kernel does not hold.

## Decision

1. **The sourcing rules cover everything an agent states**, not only what it commits: reports, hand-backs, pull request descriptions, merge summaries, and answers and questions to a member (`guideline:sourcing-and-citation` § Verify Before Stating).
2. **Verify, then state.** An agent checks a claim about the outside world, a vendor's claim included, against its owning source before stating it, and cites that source.
3. **What cannot be verified is never stated as fact.** The agent verifies first; if it cannot, it says the point is unverified, what would verify it, and that nothing may rest on it. A question to a member carries no unverified premise as fact.
4. **Claims about the repository are verified too**: a check reported as passing was run, and a file reported as saying something was read, in the session that reports it.
5. **It holds in every engine through the kernel.** `guideline:session-conduct` § Memory and Reporting points to it; the scaffold's `CLAUDE.md` and the kernel's carry it as a working agreement; the checklist-reviewer template and `guardrail:explain-back`'s reader instructions carry it as a rule; and `guardrail:external-claims` reads the pull request description beside the diff.

## Rationale

The ruling treats an unverified claim as a defect wherever it is stated, because the cost it causes does not depend on where it is written: a wrong fact in a hand-back is acted on as surely as one in a guideline, and sooner. The kernel already says what verification is (the owning source, the citation forms, the markers for unknowns), so the cheapest complete fix is to widen the scope of those rules rather than write a second standard with its own vocabulary that could drift from the first. Holding it in the kernel follows the reasoning of the Decision it extends: every engine reports and asks, so a rule an engine had to select would be missing exactly where it was forgotten.

Verification first, and marking only as a fallback, keeps the marker from becoming the easy path: a claim whose owning source can be read is read. Saying what would verify an unverified point, and that nothing may rest on it, turns an unknown into an open item the receiver can close, instead of a guess the receiver cannot see. A guardrail can read a pull request description, so `guardrail:external-claims` checks the description's claims about the outside world (items 1 to 3), through its agent in every mode (see § Consequences). Claims about the repository (item 4) are never checked, in a description or anywhere else, and a hand-back or an answer in conversation is never reviewed at all; for those the rule relies on the instructions every agent receives: the guideline, the working agreement in `CLAUDE.md`, and the reviewer templates.

**When to revisit:** when reports or hand-backs are found, over a quarter's work, to still carry unverified claims as fact (the instructions are not enough and a check on reports is needed), or when the verification cost visibly outweighs the rework it prevents.

## Options Considered

### Widen the sourcing guideline to everything an agent states, and carry it into the templates (chosen)

`guideline:sourcing-and-citation` gains § Verify Before Stating; `guardrail:external-claims` reads the pull request description; the session-conduct guideline, both `CLAUDE.md` files and the reviewer templates point to it.

**Advantages**

- One home for what verification means, so a report and a record are held to the same owning source, citation form and markers.
- Every engine receives it through the kernel pin and the scaffold, without selecting anything.
- The pull request description, the statement most often read and acted on, is checked by a guardrail that already exists.
- Reviewers and blind readers, which also report, are bound by the same rule as the sessions they review.

**Disadvantages**

- A hand-back or a conversational answer has no check behind it, and neither has a claim about the repository (item 4) wherever it is stated; the rule there depends on the agent following its instructions.
- Verifying before every outside claim costs reads and time in each session, most of all on vendor documentation.
- The external-claims reviewer reads one more text on each run.

### A separate guideline for reports and questions

A new guideline, apart from the sourcing standard, governs what an agent says outside the records.

**Advantages**

- Each guideline stays narrower.

**Disadvantages**

- Two homes for one discipline: what counts as an owning source or a marker would be stated twice and could drift.
- A session writing a record and a report in the same work reads two standards for the same question.

### Leave reports and questions to the agent's judgment

No new rule; the existing guideline governs records only.

**Advantages**

- Nothing to change or run.

**Disadvantages**

- The gap the ruling names stays open: unverified claims in reports and hand-backs are acted on and cause rework.
- Engines would each decide for themselves, and differently.

## Consequences

- `guideline:sourcing-and-citation` gains § Verify Before Stating, and its opening names reports, pull request descriptions and questions to a member.
- `guardrail:external-claims` reviews the pull request description as well as the diff, changing what `decision:2026-12-08-statements-about-the-outside-world-are-cited-to-their-owner` § Decision, item 2, says it reviews. Its hybrid form still reads the diff only, so the review-battery skill template gives the guardrail's agent the description's path in every mode, a hybrid run included (`guideline:review-battery` § Battery Modes); a hybrid pass over the description is `backlog:hybrid-external-claims-reads-the-pull-request-description`.
- `guideline:session-conduct`, the kernel's `CLAUDE.md`, the scaffold's `CLAUDE.md` template, the checklist-reviewer template and `guardrail:explain-back` § Reader Instructions each carry one line pointing to the rule; `engine-review write-reviewers` regenerates the reviewers.
- An engine receives the template and guideline changes when it moves its kernel pin. Its own `CLAUDE.md`, written by the scaffold before this change, gains the line only by hand, in that engine's own pull request: no tool rewrites a scaffold-written `CLAUDE.md` today, and the pin-update process `backlog:kernel-pin-update` intends would refuse to touch a file an engine has changed.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
