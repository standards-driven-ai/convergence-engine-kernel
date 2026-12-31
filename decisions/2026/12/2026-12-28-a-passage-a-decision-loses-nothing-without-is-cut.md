---
decision_uuid: 06f5f420-868a-41df-bb34-18fc19554550
decision_slug: 2026-12-28-a-passage-a-decision-loses-nothing-without-is-cut
title: "A passage a Decision loses nothing without is cut, and token-efficiency checks every changed Decision for one"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [decision-records, efficiency, guardrails]
decision_form: directive
revises:
  - {document_kind: decision, document_uuid: 20de4edd-61ce-4074-9da9-8eb5cbad93ac, document_title: "A Decision carries its reasons in its options and Rationale, and documents hold only what serves them", section: Decision}
cites_guardrails:
  - {document_kind: guardrail, document_uuid: 308708dc-a816-4efe-95c2-7a16070cb644, document_title: "Token Efficiency"}
---

# A passage a Decision loses nothing without is cut, and token-efficiency checks every changed Decision for one

## Challenge Statement

`guideline:writing-documents` § Decisions, 7, already says a Decision holds only what its point needs, but it gives a writer no way to tell a needed passage from a true but idle one, and no review asks it. Decisions written by agents carry what the agent considered on its way to the ruling: paths it tried and dropped, checks it ran, context that explains nothing about the choice, and the same point stated again in each section. Every such sentence is read each time the Decision is loaded, and it buries the argument a later reader needs to judge whether the ruling still holds.

## Decision

1. **A passage is tested by removing it, and judged by what it does, never by the section it sits in.** If the Decision loses nothing of its purpose, its clarity, its ruling, any reason for or against an option, or the weighing between them, the passage is noise and is cut. A passage that records how a view was formed or an act already done, and bears on nothing in the ruling, is noise wherever it sits: under an option, in the Rationale or in the Decision section, and an instruction for a one-time act already done is such a passage: a point ruling a name be changed once, before release, is spent once the rename is made, and only a standing rule the act left behind stays. Evidence a reason rests on, such as a trial result or a measurement, bears on the decision and stays. A sentence a later name or heading refers back to is kept, or rewritten so the reference still holds.
2. **Restatement, the same detail or explanation given again, is noise.** The copy cut is the one outside the section that owns the detail. A Rationale clause that repeats the Challenge Statement's context or the ruling without weighing options is restatement where it repeats their detail, and a permitted mention where it only names the point to anchor the reasons that follow. Restatement is never a brief mention a later section expands, a comparison or weighing of options in the Rationale, an option's own description, or a Consequences bullet saying what changes as a result, even where it names what was chosen; and no advantage or disadvantage of an option, nor any clause inside one, is ever cut as restatement. A Consequences bullet that states a fact does not own the reason that fact supplies to an option: a Rationale or option clause giving that reason is its only copy, and it stays, or moves under the option's advantages, never cut as restatement of the bullet. A Decision is one document, read in full, whose sections build on one another: detail sits in the section its type belongs to, an earlier section may name a point without spelling it out, and context comes before what needs it, even ahead of its usual home. A Challenge Statement spells out detail where that is its role.
3. **`guardrail:token-efficiency` asks the test of every changed Decision**, as items of its checklist, and a passage the test finds to be noise, restatement included, is a `violation`. No new guardrail is created: token-efficiency already reviews documents for bloat.

Points 1 and 2 are stated in `guideline:writing-documents` § Decisions, 7.

## Rationale

The rule already existed in words that left the judgement to instinct; a test a writer and a reviewer can both apply makes it checkable. Removal is the test because it asks the only question that matters for a passage: what the Decision would lose. What may be lost is named by function (the ruling, a reason, the weighing) rather than by section. A blind trial of the first wording, which listed the Decision's sections as what may be lost, caught most noise in narrative prose but none that sat in a protected section, such as a recollection of how a view was formed written under an option, and it flagged evidence a reason rested on as noise. Judging a passage by what it does closes the first gap, and naming evidence as something that stays closes the second. An instruction whose act is done directs nothing still to come, yet in the Decision section it reads as a standing rule. Clarity is among what the test protects, so a cut that leaves a later name pointing at nothing fails it.

Because a Decision is read in full, a passage another section already holds is read twice and tells the reader nothing new; and content spread across every section hides which one holds the detail. Placing detail by type, with context first, lets the reader take the document in one pass. Restatement is defined narrowly, with what it is not, because each excluded passage does work of its own: the Rationale's comparisons are the weighing rule 3 asks for, an option's reasons are what rule 2 protects, and a Consequences bullet says what follows from the choice rather than what the choice was; without the exclusions the rule invites cutting exactly the content a later reader needs. The exclusion for an option's reasons reaches every clause inside them, since a reason is weighed whole and a clause cut from it changes what is weighed. A fact a Consequences bullet states and the reason it gives an option do different work: the bullet says what follows, the clause says why it counted, so cutting the clause leaves the option's weighing without its reason. A Rationale clause that only names the context or the ruling anchors the reasons after it; one that repeats their detail is read twice. An instruction whose act is done is named by example because, standing in the Decision section, it reads most like a ruling.

Putting the check in the guardrail that already reviews documents for bloat keeps one question per concern and adds no reviewer to run. Its severity is `violation` for Decisions because a Decision is read in full whenever it is opened to judge a ruling, so noise there costs every later reader.

**When to revisit:** if the check is found cutting reasons a later reader needed, which would call for a narrower list of what counts as loss; or if Decisions still carry noise after review, which would call for a lint aid such as a length signal.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- Every changed Decision is read once more for noise in each review battery run; reviewers cut or flag the passages that fail the test.
- Existing Decisions are not swept; each meets the test when it is next changed.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
