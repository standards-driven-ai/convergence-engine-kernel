---
decision_uuid: ba321dd1-142b-4a07-a463-95ee4c07a9ab
decision_slug: 2026-12-28-an-assumptions-overturn-is-kept-as-a-mark
title: "An Assumption's overturn is kept as a mark naming the member, the agreement, its time and the Change that applies it"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {document_kind: decision, document_uuid: d47f9844-f1c1-4ef7-9ad7-41132eab3a91, document_title: "An Assumption records a gap filled without its owner, and its standing is computed"}
cites_decisions:
  - {document_kind: decision, document_uuid: 9ebdf23f-a631-44a4-bcfc-675d342788bf, document_title: "A member named as the one who acted counts only under that member's signed statement"}
---

# An Assumption's overturn is kept as a mark naming the member, the agreement, its time and the Change that applies it

## Challenge Statement

An Assumption fills a gap without the member who owns the answer (`decision:2026-12-08-an-assumption-records-a-gap-filled-without-its-owner`). When that member is later asked and answers otherwise, the Assumption is overturned, and a Change applies the answer. Until now nothing recorded that: the overturn lived in prose, in a Change's text or a conversation, where no tool can find it, no check can tell it was agreed, and a reader cannot tell who agreed it or when. The rulings for this were given as points in the maintainer's request (AC15); the policy on when an agent should ask is being reconsidered separately and is not settled here.

## Decision

1. **An overturn of an Assumption is always kept as a mark, never as words**: the Assumption's `overturned` field, `{member_uuid, agreed: true, stated_at, applies_to_change}`. `member_uuid` is the member who answered; `agreed: true` is the mark that the member agreed the overturn may proceed, and it accepts nothing: what replaces the Assumption is accepted only by its own mark; `stated_at` is when the member stated it, in UTC; `applies_to_change` is a reference object to the Change that applies it. No words of the answer are kept: what changed is the Change's own text.
2. **Lint checks its shape** (`ASSUMPTION_OVERTURN`): the four keys in that order, a version 4 member UUID, `agreed` true, a time in UTC, and a reference to a Change in the repository under its title.
3. **It counts only under the member's signed statement.** The field is declared `attested_by_named_member` (`decision:2026-12-28-a-member-named-as-actor-counts-only-under-their-signed-statement`), so where members and grants govern, `engine-review gate` refuses a request that adds, changes or removes it without a statement the member signed covering the Assumption.
4. **It is written by the tool**: `engine-document overturn-assumption PATH --member-uuid … --stated-at … --change UUID`, which checks the Change exists, writes the time in UTC, replaces an overturn not yet merged, and refuses to replace one merged to the default branch. `engine-document overturn-assumption PATH --remove` takes off an overturn not yet merged, for one that is dropped, and refuses one merged by the same test; a mark added and taken off within one request leaves the field as it was at the merge base, so no signed statement is called for. The Assumption's template names the field.
5. **The Assumption's schema stays at version 2**: it rose to 2 on this branch and has not shipped, so the optional field joins that rise. No record carries it yet, so no migration step is needed.
6. **Its standing is unchanged, and the mark is shown**: an overturned Assumption's computed standing is what it was; the mark records the overturn and the Change that applies it. Wherever the context tool lists an Assumption, it shows `overturned` beside the standing of one that carries the mark, so a reader following a file to its Assumptions sees it. When to ask is `decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`.

The rules a session follows are in `guideline:assumptions-objections-and-waivers` § Assumptions and `artifact-types/registry.md` § Assumption, Objection and Waiver.

## Rationale

An overturn is a member's act on a record, of the same sort as a ratification: someone with standing to answer agreed a different answer at a known moment. The kernel keeps such acts as marks, small structured fields a tool writes and lint checks, and backs them with the member's signed statement where members and grants govern; it never keeps the member's words (`guideline:members-and-grants` § Ratifying a Record). Shaping the overturn the same way means it is found, checked and signed by the mechanisms that already exist, and naming the Change ties the answer to the work that carries it out, so a reader moves from the Assumption to what replaced it. The overturn carries no capability and checks no grant, because who may overturn an Assumption belongs to the policy being reconsidered; the field can gain them when that policy is settled.

**When to revisit:** when the Decision on when to ask is ratified, and with it whether an overturn needs a capability and a grant, or changes the Assumption's computed standing; if an overturn needs to name more than one Change, or two open Changes overturn one Assumption at once; or when any of these is built, each of which the mark may then need: a check that a marked Assumption changed on the branch carries a new mark; a check that an Assumption carrying `overturned` has a successor, or a Decision ending it, in the Change the mark names; and the statement author's mark, `bounds` or `settles`, that an overturn under an adopted standard would cite.

## Options Considered

### A mark on the Assumption, shaped like a ratification (chosen)

`overturned: {member_uuid, agreed: true, stated_at, applies_to_change}`, written by a tool, checked by lint, signed through the member's statement.

**Advantages**

- One field, found where the Assumption is, readable and checkable by tools.
- The signed statement that guards marks guards it too, with no new mechanism.
- Ties the overturn to the Change that applies it.

**Disadvantages**

- A sealed record gains a field after it is written, as a ratification does; once merged with it, it is sealed again.
- `agreed` holds only `true`, a field whose value never varies; it is kept because the ruling names it as the mark of agreement, and leaving it out would make the field's meaning implicit.

### Record the overturn in the Change that applies it

**Advantages**

- No change to the Assumption.

**Disadvantages**

- The Assumption no longer tells a reader it was overturned; they must search every Change.
- Prose in a Change cannot be checked or signed as the member's act.

### A later Decision that retires the Assumption

**Advantages**

- Uses the relationships that already end a record's standing.

**Disadvantages**

- A Decision for every answered Assumption, far more weight than an answer needs.
- Still keeps no structured record of the member and the moment.

## Consequences

- `document-kinds.yaml` declares `overturned` on the Assumption; its template, `artifact-types/registry.md` and `guideline:assumptions-objections-and-waivers` describe it.
- `engine-document overturn-assumption` is added, with `--remove` for an overturn not yet merged; `without_mark` in the ratify module now takes the field it removes.
- The context tool shows the mark beside an Assumption's standing wherever it lists one.
- No document changes shape, so no migration step is needed.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
