---
decision_uuid: 1567792d-cacb-4dab-b59a-e5c5217393f0
decision_slug: 2026-12-31-a-reason-no-reader-can-check-is-cited-tested-or-labelled-as-a-claim
title: "A reason no reader can check is cited or tested, or labelled as the claim of the member who holds it"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [sourcing, decision-records]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {document_kind: decision, document_uuid: 119298f0-1c2f-410b-be9b-b4549e2a3f3c, document_title: "Where no documentation says how a tool behaves, it is tested and the test is cited"}
---

# A reason no reader can check is cited or tested, or labelled as the claim of the member who holds it

## Challenge Statement

A Decision is weighed again later by readers who were not there when it was made, and they can judge a reason only as far as they can check it. `guideline:sourcing-and-citation` cites facts about the outside world and supports the writer's own claims, but it says nothing of a reason that rests on what no reader can reach. The common case is recalled testing: a member remembers trying something and how it turned out, and no record holds the trial. Written as plain fact, such a reason reads as settled; cut, it hides what moved the ruling; either way a later reader misjudges whether the ruling still holds. `guideline:writing-documents` § Decisions, 4, also forbids attributing a reason inline, which leaves no honest way to show whose belief it is.

## Decision

1. **A reason that rests on nothing a reader can check is cited or tested**, the test under `guideline:sourcing-and-citation` § Where No Documentation Says, Test, **or, where it carried weight, kept as a claim or a supposition**, labelled as one and attributed to the member who holds it. One the Rationale sets aside or gives no weight is noise and is cut (`guideline:writing-documents` § Decisions, 7). The rule and the label's form are stated in `guideline:sourcing-and-citation` § A Reason No Reader Can Check.
2. **Such a reason comes from a member, never from an agent.** An agent cites, tests or leaves the reason out.
3. **The label is the one inline attribution a Decision makes**, an exception written into `guideline:writing-documents` § Decisions, 4.

## Rationale

Checking is what lets a later reader trust a reason, so a reason is brought to a checkable form wherever it can be: a source or a test. Where it cannot, and the reason still moved the ruling, dropping it would misstate why the ruling was made, so it stays, marked for what it is; naming its holder tells the reader whose judgement it rests on and whom to ask. One that moved nothing misstates nothing when cut, and labelling it would keep an unchecked assertion for no purpose. An agent holds no experience of its own that is not in a document or a test it can run, so an unsupported reason from an agent can only be invented. The general ban on inline attribution keeps a Decision's reasons its own prose; the label is narrow enough not to reopen it, because it marks a reason the record cannot vouch for. The rule sits in the sourcing guideline rather than in rule 7 because what counts as a reason's support is that guideline's subject, beside its rule for testing; rule 7 points to it for the cut. Keeping a labelled claim beats cutting every unsupported reason because cutting would misstate why a ruling was made wherever such a reason carried weight.

**When to revisit:** if labelled claims are found standing in for tests that could have been run, which would call for requiring the test where one is possible; or once the source kind exists (`backlog:source-documents`), which may give a recalled trial a home of its own.

## Options Considered

### In the sourcing guideline: cite or test it, or keep it labelled and attributed where it carried weight (chosen)

`guideline:sourcing-and-citation` gains § A Reason No Reader Can Check; a reason that carried weight and cannot be cited or tested is kept with the label **Claim held by** or **Supposition held by** and the member who holds it, and rule 7 of `guideline:writing-documents` points to it for the cut.

**Advantages**

- The rule sits with the rest of what counts as support, beside the rule for testing what no documentation says, so a writer checking a reason's support finds it there.
- A reason that moved the ruling stays in the Decision, so a later reader sees why the ruling was made and can judge whether it still holds.
- The label shows the reason is unchecked and names whom to ask.

**Disadvantages**

- A Decision may hold a reason no reader can check, and its weight rests on trust in the member who holds it.
- A writer of Decisions reads two guidelines for one judgement: rule 7 for the cut and the sourcing guideline for the label.
- It needs an exception to the ban on inline attribution (`guideline:writing-documents` § Decisions, 4).

### In rule 7 of the writing guideline instead

The same rule, stated in `guideline:writing-documents` § Decisions, 7, beside the removal test.

**Advantages**

- A writer of Decisions finds the whole judgement in one rule.

**Disadvantages**

- The rule concerns what supports a reason, wherever the reason is written, not only in a Decision; in rule 7 it would reach only Decisions and sit apart from the sourcing rules it depends on.
- Rule 7 is already long, and would carry a second subject.

### Cut every unsupported reason, keeping no labelled claims

A reason that cannot be cited or tested is left out of the Decision, whatever weight it carried.

**Advantages**

- Every reason in a Decision is checkable, so nothing rests on trust.
- No exception to the ban on inline attribution is needed.

**Disadvantages**

- Where such a reason carried weight, the Decision misstates why the ruling was made, and a later reader misjudges whether it still holds.
- Recalled testing, the common case, would vanish from the record entirely rather than be marked as recalled.

## Consequences

- `guideline:sourcing-and-citation` gains § A Reason No Reader Can Check, and `guideline:writing-documents` § Decisions, 4, its exception.
- A Decision may now hold a reason that is not checked, and says so where it does.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
