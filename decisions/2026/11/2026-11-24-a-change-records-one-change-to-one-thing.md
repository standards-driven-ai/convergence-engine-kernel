---
decision_uuid: f45700cb-86da-4e86-9b20-7ada6937c433
decision_slug: 2026-11-24-a-change-records-one-change-to-one-thing
title: "A Change records one change to one thing, split by what it concerns"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-24
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
---

# A Change records one change to one thing, split by what it concerns

## Challenge Statement

The Change kind (`decision:2026-11-26-the-kernel-document-kinds-and-their-fields`) needs a rule for how much one Change covers. Changes are consulted later to trace, question or revert one piece of work, so their size decides whether that is possible. One Change per pull request would bundle unrelated work; one per file would split one coherent change into fragments. Fixes of plain errors are a hard case: an audit of a workspace holding thirty products could bring a hundred kinds of typo across unrelated products at once. A request may also ask for several unrelated things together, or for things related only by a theme. Sign-off on wording and materials needs a home, and a proposal to derive a Change's `governed_by` from other Changes needed a ruling.

## Decision

- One Change covers one coherent change to one thing. A password-recovery flow is one Change; later switching its "forgot password" link to a button is another. Ten flows in one request are ten Changes. In an application for academic writing, formatting citations is one Change and finding related personal works is another. Transferring funds, ordering groceries and a note to a teacher, asked in one request, are three Changes. Work related only by theme (a note to a child's new teacher, ordering the class books and shopping for clothes for the new school year) is not one Change.
- Fixes of typos and plain errors are split by what they concern (product, feature, document). They are one Change only when they are the same fix everywhere.
- A pull request usually holds many Changes, broken down as Decisions are.
- Sign-off on wording and materials is a sign-off on their Change.
- `governed_by` is stated on each Change, not derived from other Changes.

## Rationale

A Change is worth keeping because someone will later consult it: to see why a product looks as it does, to question one piece of work, or to revert it. The size that serves that reader is one coherent change to one thing, so the test for every case is what the record will be consulted for. A Change per pull request fails that test because a request is a bundle of asks, and asking for things at the same time does not make them one change. A theme fails it too: a teacher's note, class books and clothing all concern a new school year, but they are about a person to write to, course materials and clothing, and each would be looked up on its own.

Plain-error fixes are where the temptation to bundle is strongest, since they are small and arrive together. Grouping them only because they were raised at once would mix a blog, an application and internal documentation in one record, with typos as the only link, and a product's history would then hold fixes to products it has nothing to do with. Splitting by what they concern keeps each product's history about that product. The one exception is the same fix applied everywhere, which is one coherent change.

Sign-off belongs with the Change because a Change is the record of what was made, so approving the wording or material is approving that Change. Deriving `governed_by` from other Changes saves writing but opens a path for a mistake in one record to spread into others, and no gain was found that would justify that risk or a mitigation for it; stating it on each Change keeps each record answerable for itself.

**When to revisit:** if Changes sized this way prove too many to review; if a case is made, with a mitigation, for deriving `governed_by`.

## Options Considered

### One Change per coherent change to one thing (chosen)

Each Change covers one flow, one feature change or one fix, whatever request brought it; a pull request holds as many Changes as it has such changes.

**Advantages**

- Each record has one subject, so it can be traced, questioned or reverted without touching unrelated work.
- A product's history holds only changes to that product, which is what a later reader looking at that product needs.
- The same breakdown as Decisions, so agents and reviewers apply one habit to both.
- A request with many unrelated asks still reads clearly: one request, many Changes, each about one thing.

**Disadvantages**

- A large request produces many records, each to write and review.
- Agents must judge where one coherent change ends, which takes care in borderline cases.

### One Change per pull request

Every change a pull request makes is recorded in one Change.

**Advantages**

- Fewest records; one per merge.

**Disadvantages**

- Unrelated work shares one record and cannot be traced, questioned or reverted alone.
- A request's asks are bundled only because they arrived together, which says nothing about what changed.
- A product's history fills with work on other products.

### One Change for all plain-error fixes in a request

Typos and plain errors fixed in one request share one Change, whatever they concern.

**Advantages**

- Simple to write, and the fixes are small.

**Disadvantages**

- Mixes unrelated products, features and documents in one record, related only by having been raised at once.
- Such a record is of no value when one product's history is consulted later.

### `governed_by` derived from other Changes

A Change's governing standards are inferred from other Changes instead of stated on it.

**Advantages**

- Less to write on each Change; a context tool might find the related Changes.

**Disadvantages**

- A mistake in one record can spread into every Change derived from it.
- No benefit was found that would make that risk worthwhile, and no mitigation was proposed.

## Consequences

- Agents split a request's work into Changes by subject before committing.
- Sign-off settings for materials apply to their Changes.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
