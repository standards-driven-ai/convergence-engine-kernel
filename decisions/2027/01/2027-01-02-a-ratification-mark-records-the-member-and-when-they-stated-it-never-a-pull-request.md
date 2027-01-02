---
decision_uuid: 307e4253-5e77-4779-b66a-3194b21e4ddf
decision_slug: 2027-01-02-a-ratification-mark-records-the-member-and-when-they-stated-it-never-a-pull-request
title: "A ratification mark records the member and when they stated the approval in session, never a pull request"
record_schema_version: 1
scope: repository
decided_on: 2027-01-02
concerns: [decision-records, sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T03:13:07.424000Z"}
revises:
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability", section: Decision}
related_records:
  - {record_kind: guideline, record_uuid: 88e96158-457b-49cf-9154-030eb3237b34, record_title: "Members, Grants and Ratification"}
---

# A ratification mark records the member and when they stated the approval in session, never a pull request

## Challenge Statement

A ratification mark brings a record into force on a member's approval. The record shape has allowed a mark to name where the member signed, `source`, and described it as the host review, a pull request (`artifact-types/registry.md` § Decision and § Change). But a member's approval does not come from a pull request: the member states it to the agents working for them, and the mark's `stated_at` already records that statement's time in UTC. A pull request named in a mark is also a pull request cited in a record, which `decision:2026-12-16-no-record-cites-a-pull-request` rules out, with no exception for the mark.

## Decision

1. **A ratification mark records the member, the capability and the grant where one applies, the day, and the UTC time the member stated the approval in session** (`member_uuid`, `capability`, `grant` with `covered_as`, `ratified_on`, `stated_at`). `stated_at` is what records that the approval was stated in session, to an agent working for the member.
2. **A mark never names a pull request**, in `source` or anywhere else. `engine-record ratify` refuses a `--source` that names one, and lint refuses one in any mark (`MARK_NAMES_PULL_REQUEST`).
3. **No mark written before this Decision names a pull request**, so none needs correcting. The record templates' comment lines, which showed `source` as the pull request or the host review, now show `stated_at`.

The rule: `artifact-types/registry.md` § Decision and § Change; `guideline:members-and-grants` § Ratifying a Record.

## Rationale

The mark exists to say who approved the record and when, so that the approval can be checked against the member's grant. A member approves by stating it to their agents, and the time of that statement is what the mark can attest. A pull request is where the work was reviewed, not where the member approved it, and naming it would make the mark a second place the record cites a pull request. 

**When to revisit:** when members approve somewhere other than in a session with their agents, such as by signing a statement record, and the mark needs to name where.

## Options Considered

### `stated_at` records the statement in session (chosen)

The mark keeps its fields; `stated_at` is the statement's time and stands for the statement having been made in session.

**Advantages**

- Every mark written from a stated approval already has this shape, so none changes.
- One field says when and, by being there, that the approval was stated.

**Disadvantages**

- A reader must know that `stated_at` means stated in session; the registry says so.

### A separate field, `stated_in: session`

The mark gains a field naming where the approval was stated, with `session` its only value.

**Advantages**

- The mark says in a word that the approval was stated in session.

**Disadvantages**

- A field with one value adds nothing `stated_at` does not already say, and every existing stated mark would need it added.

### Keep `source` for the pull request

The mark may still name the pull request as where it was signed.

**Advantages**

- Nothing changes.

**Disadvantages**

- A pull request is not where a member approves, and a mark naming one is a record citing a pull request.

## Consequences

- `artifact-types/registry.md` § Decision and § Change say a mark never names a pull request and that `stated_at` records a statement in session. `guideline:members-and-grants` § Ratifying a Record says the same.
- `engine-record ratify` refuses a `--source` naming a pull request, and lint gains `MARK_NAMES_PULL_REQUEST`, run on every mark. A search of the kernel, the engines and the standards repository on 2027-01-02 found no mark naming one.
- `templates/records/decision.template.md` and `templates/records/change.template.md` show a mark with `stated_at`. The example in `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`, which is sealed, still shows `source` as the host review's address; this Decision revises that part of its ruling.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
