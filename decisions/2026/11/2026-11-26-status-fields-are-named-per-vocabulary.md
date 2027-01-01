---
decision_uuid: 23e42655-b1ef-4393-b86f-00c5767d0016
decision_slug: 2026-11-26-status-fields-are-named-per-vocabulary
title: "Living documents store a status named for its vocabulary; a sealed record's standing is computed"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-26
concerns: [decision-records, vocabulary]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 35d6fff1-5bac-485c-bf4f-b581f36f7e68, document_title: "Later documents supersede, revise, extend or retire earlier ones, and a supersession accounts for every reviser and extender"}
---

# Living documents store a status named for its vocabulary; a sealed record's standing is computed

## Challenge Statement

A `status` stored on every document, Decisions included, beside "superseded by", "revised by" and "extended by" derived from later records, lets a sealed record's stored status disagree with the records that end it; a sealed record cannot be edited to fix it, so a Decision could read as active while a later Decision supersedes it. Statuses also come from different vocabularies: a fact's status, a knowledge document's, a Decision's and a Change's mean different things, yet one `status` field would hold them all. What a status must express had to be settled as concisely as possible without losing meaning, and computing a sealed record's standing was acceptable only if superseding, revising, extending and retiring lost nothing and performance did not change meaningfully.

## Decision

**Living documents** (edited in place) store their status in a field named for its vocabulary, with that vocabulary in `registries/`:

- a backlog item: `backlog_item_status` (`registry:backlog-item-statuses`, holding `open` only; a second value needs a ruling);
- a registry: `standing` (`registry:standings`);
- engine kinds name theirs the same way, for example `fact_status`, `knowledge_status`, `wording_status`, and `progress_state` for progress.

**Sealed records** (Decisions, rulings, grants, Assumptions) store no status. One pure kernel function, `compute_standings`, computes each one's standing; both `engine-lint` and `engine-context-retrieval` use it. The first rule that matches decides:

1. **draft**: the record has no `ratified` mark, or is not yet on the default branch;
2. **retired**: a record that has ever been in force lists it in `retires`;
3. **superseded**: a record that has ever been in force lists it in `supersedes`;
4. **expired**: today is past its `expires_on`, computed only when queried, never in lint;
5. **active**: none of the above.

In force means marked and on the default branch; lint on a branch treats the branch's marks as they will be once merged. Ending a successor never revives the record it replaced. Beside the standing, notes list every reviser and extender that has ever been in force, show the head of each chain, and say "target superseded" where it applies. Standing is stored in the index and recomputed in full on each refresh; only `expired` is computed at query time.

The fields and the order of the rules, for usual work: `artifact-types/registry.md` § The Document Header and § Computed Standing.

## Rationale

The perspective that decided this is to express what each kind of document needs, as concisely as possible without losing meaning, and to make contradictory states impossible by how the dimensions are arranged rather than by care. Documents differ in shape, so their statuses differ too: a living document changes in place and its status is a fact about it, while a sealed record never changes and its standing is a fact about the records that came after it. Different status shapes for different kinds of document follow from that.

For living documents, a status named for its vocabulary says which set of values it holds, so a fact's `disputed` and a Decision's standing are never compared as if they were one field; this is the field-name rule applied to statuses. One `status` key with a vocabulary per kind would be one name for many value sets, which that rule exists to prevent.

For sealed records, computing standing from the records that end them removes the second copy that could disagree, and makes it impossible for a record to be both active and superseded. The vocabulary keeps only what must be said. Active and superseded carry most of the meaning: superseded says that something else has taken the record's place. Retired is different and also needed: the record is set aside, with nothing taking its place. Revision is not a standing at all but a relationship: a record can be active while parts of it are revised by later records, which may themselves be revised, and the notes show that chain. Draft fits documents in progress and is useful within a pull request, though a draft should rarely survive a merge; it does not fit actions being tracked, which is one more reason actions get their own status fields. Ratified is not a slot in this list: it is a separate mark that a record carries whatever its standing, so it is the mark, not a status, that ends a draft.

The ruling's two conditions hold. Nothing is lost: every stored status maps onto a computed standing (a proposal is a draft, a ratified record is active, and a withdrawn one is retired), chains and governance tracing are unchanged, and withdrawing a Decision now takes a later record that says why. Performance does not change meaningfully: measured on the 97 Decisions of an existing engine, computing every standing takes 0.22 ms against 102 ms to parse the front matter that lint and the index already parse, and 10,000 synthetic records take 14 ms. `expired` depends on today's date, so lint never computes it, which keeps lint results reproducible.

**When to revisit:** if a living kind needs two status vocabularies at once; if computing standings stops being small beside parsing.

## Options Considered

### Per-vocabulary status names on living documents; computed standing on sealed ones (chosen)

**Advantages**

- Each field names its vocabulary, so unrelated value sets never share a key and a reader knows which values a field may hold.
- No stored status can disagree with the records that end a sealed record, and a record can never be both active and superseded.
- Each kind of document gets the status shape its nature needs: a stored status where the document changes in place, a computed standing where it is sealed.
- Nothing that superseding, revising, extending or retiring expressed is lost, and computing standings costs well under one percent of the parsing lint already does.

**Disadvantages**

- More field names: one per vocabulary.
- Reading a sealed record's standing needs the index or lint, not the file alone.

### `status` on every living kind, its vocabulary named by the kind

**Advantages**

- One key to learn.

**Disadvantages**

- One name for many value sets, which the field-name rule rules out: a query or a store holding `status` cannot tell a fact's values from a Decision's.

### A stored status on sealed records too

**Advantages**

- Standing is readable in the file itself.

**Disadvantages**

- A sealed file cannot be edited when a later record ends it, so the stored value goes stale or needs a sealed-record exception each time.
- A stale value lets a record read as active while a later record supersedes it.

### Ratified as a status value

A lifecycle with ratified as one of its states, beside draft, active and superseded.

**Advantages**

- One field says both whether a record was approved and whether it is in force.

**Disadvantages**

- Ratification is not a stage a record leaves: a ratified record may be active, superseded or retired, so ratified would have to be every state at once. It is a mark the record carries, apart from its standing.

## Consequences

- `compute_standings` is built in the kernel and replaces stored Decision statuses in every engine.
- Retrieval recipes that filtered on a stored status filter on computed standing, and label superseded Decisions instead of listing them as binding.
- A retired backlog item is still deleted, with what resolved it attested; `open` is the only stored value.
- The relationship fields that standing reads are decided in `decision:2026-11-26-later-documents-relate-to-earlier-ones`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
