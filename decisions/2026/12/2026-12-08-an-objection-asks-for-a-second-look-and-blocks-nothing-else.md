---
decision_uuid: 3fdda03b-f1e6-4f60-b232-80eb294b71c6
decision_slug: 2026-12-08-an-objection-asks-for-a-second-look-and-blocks-nothing-else
title: "An objection asks for a second look at a Change or a Decision, and blocks nothing else"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T00:08:00Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
---

# An objection asks for a second look at a Change or a Decision, and blocks nothing else

## Challenge Statement

A member who disagrees with a Change or a Decision in force needs a recorded way to say so without reverting it, and its outcome must be traceable. `decision:2026-11-26-the-kernel-document-kinds-and-their-fields` settles that raising one takes `raise-objection`, that it may target a Decision as well as a Change, that the record objected to stays in force and nothing unrelated is blocked, and that an objection is urgent or not; it leaves its fields, home and how it is resolved to this Decision. A record signed into force must be sealed, so an objection cannot carry a status that changes after it is signed.

## Decision

- **Fields:** `objection_uuid`, `objection_slug` (dated), `title`, `scope`, `raised_on`; `objects_to`, a reference to a Change or a Decision; `urgent`, present only when it is; `ratified`, the raiser's mark under `raise-objection`. Sections: Objection, Requested Outcome. Sealed.
- **Home:** `objections/{YYYY}/{MM}/`, in the repository of the record it objects to.
- **Resolution** is a later Change or Decision that lists it in `resolves_objections` and says in its Rationale whether it is upheld or dismissed, and why; a raiser's withdrawal is recorded the same way. An objection no record resolves is open.
- Only members raise objections; an agent records a backlog item.
- The rules are `guideline:assumptions-objections-and-waivers` § Objections.

## Rationale

Sealing the objection and telling its outcome on the resolving record follows the rule that a signed record never changes: the raiser's words stay as signed, and the reasoning for the outcome has one home, on the record that acts on it. Whether an objection is open is then computed, as standing is for other sealed records, instead of stored in a field that a resolution must remember to update. Keeping the objection beside the record it concerns means whoever reads that record's repository finds the objections to it.

**When to revisit:** when objections to Decisions behave differently enough from objections to Changes that one kind strains to hold both; when an outcome needs a vocabulary a tool reads rather than prose.

## Options Considered

### Sealed, resolved by a later record (chosen)

**Advantages**

- The raiser's signed text never changes, and the outcome lives once, on the record that acts on it.
- Open or resolved is computed, so it cannot disagree with the records.

**Disadvantages**

- Whether an objection was upheld or dismissed is read from the resolving record's prose, not from a field.

### A living objection with a stored status

`objection_status` (`open`, `upheld`, `dismissed`, `withdrawn`) and `resolved_by` on the objection.

**Advantages**

- The outcome is read from the objection alone.

**Disadvantages**

- A record signed into force must be sealed, so the raiser's mark could not stand on a record whose status later changes.
- The status and the resolving record can disagree.

### A backlog item for each objection to a Decision

**Advantages**

- One fewer kind for Decisions.

**Disadvantages**

- A backlog item carries no urgency and names no one who may resolve it, and objections would have two homes.

## Consequences

- The kind is declared in `document-kinds.yaml`; Changes and Decisions gain `resolves_objections`; `engine-document new objection` writes one.
- The steward lists open objections, and routes an urgent one to a member who may resolve it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
