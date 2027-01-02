---
decision_uuid: 4ac6888f-d731-4a04-8257-bd4b02e59fcd
decision_slug: 2026-12-09-citation-forms-are-a-data-shape-pattern
title: "The citation forms are a data-shape pattern, which the sourcing guideline cites"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-09
concerns: [sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T15:48:27Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
revises:
  - {document_kind: decision, document_uuid: 10937579-5e30-42bf-afdb-15a37b226512, document_title: "Statements about the outside world are cited to the party that owns them, and a guardrail checks it", part: "Decision item 1: the guideline holds the citation forms"}
cites_decisions:
  - {document_kind: decision, document_uuid: e8b49ab0-e6d1-4480-8afb-fdbc282bdd3f, document_title: "A pattern states a shape to apply, and a guideline guides how to choose"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: c9794125-122c-41fc-9a2f-32635155bcc2, document_title: "Sourcing and Citation"}
cites_patterns:
  - {document_kind: pattern, document_uuid: 6ef58f89-2e4c-42b6-9b8d-21fe91e359e8, document_title: "A Citation"}
---

# The citation forms are a data-shape pattern, which the sourcing guideline cites

## Challenge Statement

`decision:2026-12-08-statements-about-the-outside-world-are-cited-to-their-owner` § Decision item 1 placed the citation forms in `guideline:sourcing-and-citation`. `decision:2026-12-08-a-pattern-states-a-shape-and-a-guideline-guides-a-choice`, ruled the same day, puts a shape to apply in a pattern and the guidance on choosing in a guideline (`guideline:writing-documents` § Guidelines and Patterns). The four citation forms are a shape: each says what parts a citation for one kind of source holds. While the two rulings conflict, the guideline cannot follow both, and it cannot be put in force while the placement is unsettled.

## Decision

1. **The four citation forms are a data-shape pattern**, `pattern:citation-form`: a web source, a surface no link reaches, a document, and a member's statement, each with the parts it holds, and the rule that a date alone is never a citation.
2. **`guideline:sourcing-and-citation` § Citation Form cites the pattern** and no longer states the forms. The guideline keeps which statements need a citation, whose source counts, how unknowns are marked, and how an absence claim is searched.
3. This revises `decision:2026-12-08-statements-about-the-outside-world-are-cited-to-their-owner` § Decision item 1 only where it puts the citation forms in the guideline. The rest of that Decision stands.

## Rationale

The perspective that decided this is that one test should place every text, with no exception to remember: a shape to apply is a pattern, and guidance on choosing is a guideline. The citation forms meet the pattern side of that test. Each form lists the parts a citation holds, and which form applies follows from the kind of source with no weighing. Moving them gives them the home every other shape in the kernel has, with a conformance question a check can ask. The guideline keeps the judgments, which are what it exists for. Keeping the forms in the guideline as a ruled exception would cost nothing now, but it would leave a precedent that a shape may sit in a guideline whenever an earlier Decision put it there.

**When to revisit:** when choosing a citation's form takes weighing that the pattern cannot state, or when the split between the pattern and `artifact-types/registry.md` § Citing Sources (how a citation is dated) leads writers to miss one of the two.

## Options Considered

### Move the forms to a data-shape pattern (chosen)

`pattern:citation-form` states the four forms. The guideline's § Citation Form cites it.

**Advantages**

- One test places every text, so no reader has to know that this shape is an exception.
- Which form applies follows from the kind of source with no weighing, so the forms are a shape by that test, not guidance.
- The forms gain a conformance question a check can ask of each citation.
- The guideline holds only guidance, which keeps it shorter to read before writing.

**Disadvantages**

- A writer reads one more document to learn what a citation holds.
- The forms and the dating rule in `artifact-types/registry.md` § Citing Sources are still two homes, as they were before.

### Keep the forms in the guideline as a ruled exception

The sourcing Decision's placement stands, and the guideline keeps the forms.

**Advantages**

- It costs nothing now: no document moves, and no writer reads a new document.
- The guideline stays self-contained, so a writer learns what needs a citation and how to write it in one place.
- The ratified sourcing Decision stands unrevised.

**Disadvantages**

- It breaks the pattern-and-guideline test for one shape, and sets a precedent that an earlier placement outranks the test.
- The forms have no conformance question of their own.

## Consequences

- `pattern:citation-form` is added, and `registry:patterns` lists it.
- `guideline:sourcing-and-citation` § Citation Form keeps its heading, so `guardrail:external-claims` and other texts that cite the section still resolve; the section now points at the pattern.
- `artifact-types/registry.md` § Citing Sources keeps the dating rule unchanged.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
