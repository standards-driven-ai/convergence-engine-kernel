---
decision_uuid: 06f5f420-868a-41df-bb34-18fc19554550
decision_slug: 2026-12-28-a-passage-a-decision-loses-nothing-without-is-cut
title: "A passage a Decision loses nothing without is cut, and token-efficiency checks every changed Decision for one"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [decision-records, efficiency, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
revises:
  - {document_kind: decision, document_uuid: 20de4edd-61ce-4074-9da9-8eb5cbad93ac, document_title: "A Decision carries its reasons in its options and Rationale, and documents hold only what serves them", section: Decision}
cites_guardrails:
  - {document_kind: guardrail, document_uuid: 308708dc-a816-4efe-95c2-7a16070cb644, document_title: "Token Efficiency"}
---

# A passage a Decision loses nothing without is cut, and token-efficiency checks every changed Decision for one

## Challenge Statement

`guideline:writing-documents` § Decisions, 7, already says a Decision holds only what its point needs, but it gives a writer no way to tell a needed passage from a true but idle one, and no review asks it. Decisions written by agents carry what the agent considered on its way to the ruling: paths it tried and dropped, checks it ran, context that explains nothing about the choice, and the same point stated again in each section. Every such sentence is read each time the Decision is loaded, and it buries the argument a later reader needs to judge whether the ruling still holds.

## Decision

1. **A passage is tested by removing it, and judged by what it does, never by the section it sits in.** If the Decision loses nothing of its purpose, its clarity, its ruling, any reason for or against an option, or the weighing between them, the passage is noise and is cut. History is a narrative of how the Decision came to be, such as how a view was formed or what was tried; a passage of history that bears on nothing in the ruling is noise wherever it sits: under an option, in the Rationale or in the Decision section, and an instruction for a one-time act already done is such a passage: a point ruling a name be changed once, before release, is spent once the rename is made, and only a standing rule the act left behind stays; where one sentence holds both, only the spent part is cut. A sentence in the Decision section that states what must happen is a ruling; one that explains why is a reason, and moves to the Rationale. A Consequences bullet that states what the Decision brings about is a consequence, never history, whether the change that carries it out lands with the Decision or later. Evidence a reason rests on, such as a trial result or a measurement, bears on the decision and stays. A sentence a later name or heading refers back to is kept, or rewritten so the reference still holds.
2. **Restatement, the same detail or explanation given again, is noise.** The copy cut is the one outside the section that owns the detail. A Rationale clause that repeats the Challenge Statement's context or the ruling without weighing options is restatement where it repeats their detail, and a permitted mention where it only names the point to anchor the reasons that follow; a Rationale copy of a ruling is cut only where the Decision section states that ruling. A Rationale clause that repeats an option's own reason follows the same rule: where it names the reason only as the premise of a weighing that compares the options, it is a permitted anchor; where it repeats the reason's detail, or restates it without weighing, it is restatement. Restatement is never a brief mention a later section expands, a comparison or weighing of options in the Rationale, a cost weighed against a benefit of the chosen course included even where no competing option is listed, an option's own description, or a Consequences bullet saying what changes as a result, even where it names what was chosen; and no advantage or disadvantage of an option, nor any clause inside one, is ever cut as restatement. A Consequences bullet that states a fact does not own the reason that fact supplies to an option: a Rationale or option clause giving that reason is its only copy, and it stays, or moves under the option's advantages, never cut as restatement of the bullet. A comparison given a second time within the Rationale is restatement. A Decision is one document, read in full, whose sections build on one another: detail sits in the section its type belongs to, an earlier section may name a point without spelling it out, and context comes before what needs it, even ahead of its usual home. A Challenge Statement spells out detail where that is its role.
3. **`guardrail:token-efficiency` asks the test of every changed Decision**, as items of its checklist, and a passage the test finds to be noise, restatement included, is a `violation`. No new guardrail is created: token-efficiency already reviews documents for bloat.

Points 1 and 2 are stated in `guideline:writing-documents` § Decisions, 7.

## Rationale

The rule already existed in words that left the judgement to instinct; a test a writer and a reviewer can both apply makes it checkable. Removal is the test because it asks the only question that matters for a passage: what the Decision would lose. What may be lost is named by function (the ruling, a reason, the weighing) rather than by section. A blind trial of the first wording, which listed the Decision's sections as what may be lost, caught most noise in narrative prose but none that sat in a protected section, such as a recollection of how a view was formed written under an option, and it flagged evidence a reason rested on as noise. Judging a passage by what it does closes the first gap, and naming evidence as something that stays closes the second. An instruction whose act is done directs nothing still to come, yet in the Decision section it reads as a standing rule. Clarity is among what the test protects, so a cut that leaves a later name pointing at nothing fails it.

Because a Decision is read in full, a passage another section already holds is read twice and tells the reader nothing new; and content spread across every section hides which one holds the detail. Placing detail by type, with context first, lets the reader take the document in one pass. Restatement is defined narrowly, with what it is not, because each excluded passage does work of its own: the Rationale's comparisons are the weighing rule 3 asks for, an option's reasons are what rule 2 protects, and a Consequences bullet says what follows from the choice rather than what the choice was; without the exclusions the rule invites cutting exactly the content a later reader needs. The exclusion for an option's reasons reaches every clause inside them, since a reason is weighed whole and a clause cut from it changes what is weighed. A fact a Consequences bullet states and the reason it gives an option do different work: the bullet says what follows, the clause says why it counted, so cutting the clause leaves the option's weighing without its reason. A Rationale clause that only names the context or the ruling anchors the reasons after it; one that repeats their detail is read twice. A ruling's copy in the Rationale is cut only where the Decision section holds the ruling, since otherwise the cut removes the ruling itself, and a standing rule sharing a sentence with a spent instruction stays for the same reason. Weighing a cost against a benefit of the chosen course is the weighing rule 3 asks for even with no rival listed; a comparison made twice is read twice. A reason left in the Decision section reads as part of what must happen, so it moves to the Rationale, where it is weighed. The same holds for an option's own reason in the Rationale: named as the premise of a comparison it anchors the weighing, while its detail already sits under the option. A consequence is what the Decision brings about; whether the change that carries it out lands with the Decision or later does not make it any less a consequence, and a reader judging the ruling needs it either way. An instruction whose act is done is named by example because, standing in the Decision section, it reads most like a ruling.

Putting the check in the guardrail that already reviews documents for bloat keeps one question per concern and adds no reviewer to run. Naming the spent instruction and the sentence referred back to outweighs the cost of two clauses, since each closes a case the bare test left to the reviewer's eye. Restatement is a `violation` rather than advisory padding because a Decision is read in full whenever it is opened to judge a ruling, so a repeat left in place costs every later reader; the risk of over-cutting is met by defining restatement narrowly rather than by lowering its severity.

**When to revisit:** if the check is found cutting reasons a later reader needed, which would call for a narrower list of what counts as loss; or if Decisions still carry noise after review, which would call for a lint aid such as a length signal.

## Options Considered

### Name spent instructions and sentences referred back to in rule 7 (chosen)

Rule 7 keeps its test of what a passage does, and adds two clauses: an instruction for a one-time act already done is history, even in the Decision section, and a sentence a later name or heading refers back to is kept or rewritten.

**Advantages**

- A reviewer is told outright that a done instruction is history wherever it sits; standing in the Decision section, such an instruction reads like a ruling, and a test of what a passage does leaves the reviewer to see past that unaided.
- The example of a spent pre-release rename shows what stays: the standing rule the act left behind, not the clause directing it.
- A cut never leaves a later name or heading pointing at nothing, so the clarity the test protects is not lost to the test itself.

**Disadvantages**

- Two more clauses for every writer and reviewer to read, in a rule already long.
- Each named case can be read as the whole list, so a reviewer may miss a kind of history the clauses do not name.

### Leave rule 7 as it was

Rule 7 judges a passage by what it does, with no clause for one-time acts or sentences referred back to.

**Advantages**

- The shortest rule: one test, applied to every passage alike, with nothing to read as a closed list.
- A done instruction already bears on nothing still to come, so the test reaches it in principle.

**Disadvantages**

- A done instruction in the Decision section looks like a ruling, so a reviewer applying the bare test keeps it.
- Nothing tells a reviewer to look for a later reference before cutting, so a cut can strand a name the rest of the Decision uses.

### Restatement is noise, found at `violation` severity (chosen)

A passage that gives again detail or explanation another section owns is noise under the removal test, and token-efficiency reports it as a `violation`, as it reports other noise in a changed Decision.

**Advantages**

- A repeat is removed before the Decision merges, so no later reader pays for it.
- A Decision is read in full every time it is opened to judge a ruling, so a repeat costs every reading, not one.
- One severity for all noise in a Decision keeps the guardrail's findings simple to act on.

**Disadvantages**

- A misjudged repeat is cut rather than flagged, so an over-broad reading removes content a reader needed; the narrow definition and its exclusions exist to contain that.
- A `violation` stops the review until it is resolved, which adds friction where a repeat is minor.

### A repeat gets only an `advisory` finding, under the padding item

Restatement is treated as padding: token-efficiency's "no preamble, recap or padding" item names it, at the guardrail's default `advisory` severity.

**Advantages**

- Lighter friction: a repeat is pointed out without stopping the review.
- A misjudged repeat costs nothing, since an advisory finding need not be acted on.

**Disadvantages**

- Advisory findings may be left unresolved, so repeats stay and accumulate across Decisions.
- Every later reading of the Decision pays for each repeat left in it.
- Noise in a Decision would be graded two ways, a repeat advisory and history a violation, though both cost the reader the same.

## Consequences

- Every changed Decision is read once more for noise in each review battery run; reviewers cut or flag the passages that fail the test.
- Existing Decisions are not swept; each meets the test when it is next changed.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
