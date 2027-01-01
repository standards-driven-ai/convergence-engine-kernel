---
decision_uuid: 35d6fff1-5bac-485c-bf4f-b581f36f7e68
decision_slug: 2026-11-26-later-documents-relate-to-earlier-ones
title: "Later documents supersede, revise, extend or retire earlier ones, and a supersession accounts for every reviser and extender"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-26
concerns: [decision-records]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [da5c65098fce506c99e46bda0730e2cad24755c8, 5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 23e42655-b1ef-4393-b86f-00c5767d0016, document_title: "Living documents store a status named for its vocabulary; a sealed record's standing is computed"}
  - {document_kind: decision, document_uuid: e019e66b-44bf-4b55-88e9-98f2fc72f738, document_title: "Engines cite only the kernel and the standards they select, and state their own boundaries"}
---

# Later documents supersede, revise, extend or retire earlier ones, and a supersession accounts for every reviser and extender

## Challenge Statement

A sealed record is never edited once in force, so everything that changes it is said by a later document. Supersession alone cannot say that a later document changes part of a Decision, adds to it, or ends it with nothing in its place, yet ratified Decisions need all of these, each saying something supersession cannot. Keeping these relationships raised a question nothing answered: when a later Decision supersedes the original, what happens to a Decision that revises or extends it? Computed standing marks such a record "target superseded" but does not say whether it stays in force.

## Decision

**Relationship fields**, written on the later document only, each a list of reference objects:

| Field | Meaning |
| --- | --- |
| `supersedes` | Replaces the cited document entirely |
| `revises` | Changes part of it; each entry names the part with `section` or `part` |
| `extends` | Adds to it without changing it |
| `retires` | Ends it with nothing in its place (replaces a stored withdrawn status) |
| `carries_forward` | Keeps a reviser or extender of a superseded document in force, now against this document |

`related_records` cites documents without changing them; `related_paths` cites repository paths, which are not documents.

**Supersession accounts for revisers and extenders.** When a document supersedes another, it lists every in-force document that revises or extends the superseded one, either in `supersedes` (absorbed or dropped) or in `carries_forward` (still in force, now against the new document). Lint refuses a supersession that leaves one unaccounted for. A carried-forward document's notes show its new target. No sealed record is edited.

**Lint checks** that:

- each relationship target is in the same repository or in the pinned kernel or a pinned standard module (`RELATION_TARGET`);
- the target's `decided_on` comes first, with merge order breaking ties on one date;
- there are no cycles (`RELATION_ACYCLIC`);
- each document has at most one successor (`ONE_SUCCESSOR`);
- nothing relates to a document that is already ended;
- every reviser and extender is accounted for on supersession.

The fields and checks, for usual work: `artifact-types/registry.md` § Decision.

## Rationale

The perspective that decided this is that each relationship says something different, and losing any of them loses meaning a later reader needs. Superseding says another document has taken this one's place. Revising says the document is still in force but only partly, because later documents have changed parts of it, and those may themselves be revised in turn. Extending says something was added without changing what was there. Retiring says the document is set aside entirely, with nothing taking its place, which is not the same as being superseded. Ratified Decisions rely on these distinctions; collapsing them into supersession alone would lose what they say.

The form follows from records being sealed. Writing a relationship only on the later document keeps the earlier record unedited. Reference objects let one field cite a Decision, a ruling or a grant, all of which can be superseded, and say what kind of document each target is. `part` lets a revision name a part that is not a heading (for example "the pins stay unchanged"), where a heading-only reference could not. `retires` makes ending a document an act with a reason, recorded by a later document, instead of a status someone flips.

The accounting rule answers the open question. Without it, a reviser of a superseded Decision would sit in force against a target that no longer is, and nobody would have said whether it should. Leaving it in force by default keeps a change nobody decided to keep; ending it by default loses a change that may have been meant to outlive its target. Requiring the superseding document to say which puts the choice with the person ratifying the supersession, at the moment they have the context, and lint makes sure the choice is made.

**When to revisit:** if `carries_forward` lists grow long enough that a supersession is hard to review; if a merge step arrives that can check documents landing together.

## Options Considered

### Four relationships plus `carries_forward`, with lint enforcing the accounting (chosen)

**Advantages**

- Every relationship a later document needs is expressed, each with its own meaning: replaced, partly changed, added to, or set aside.
- No reviser or extender is left in an undecided state, and the choice is made by whoever ratifies the supersession, when the context is at hand.
- Sealed records stay sealed: every relationship is written on the later document.

**Disadvantages**

- A supersession must list every in-force reviser and extender of its target.

### Supersession only

**Advantages**

- One relationship to learn and check.

**Disadvantages**

- A partial change or an addition can only be recorded by replacing the whole document, or not at all, which loses the distinct meanings of a revision and an extension.
- Ending a document with nothing in its place has no record of its own.

### Leave revisers and extenders in force with a "target superseded" note

**Advantages**

- Nothing extra to write on a supersession.

**Disadvantages**

- Whether the reviser still binds is never decided by anyone.

### Revisers and extenders end automatically when their target is superseded

**Advantages**

- No list to maintain.

**Disadvantages**

- A reviser meant to outlive its target is lost silently.

### Lint refuses two in-force records revising the same section

**Advantages**

- Catches overlapping partial changes.

**Disadvantages**

- Fails on ratified records that legitimately revise one part several times over time; the notes show every reviser in order instead.

## Consequences

- The kernel's Decision kind carries `supersedes`, `revises`, `extends`, `retires`, `carries_forward` and `related_paths`.
- Retrieval's later-records recipes read `retires` and `carries_forward`, and read only the relationship fields of sealed kinds (a relationship between standard modules is not a Decision relationship).
- Which repositories a target may sit in is decided in `decision:2026-11-26-engines-cite-only-the-kernel-and-selected-standards`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
