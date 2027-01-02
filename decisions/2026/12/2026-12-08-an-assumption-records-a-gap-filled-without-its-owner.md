---
decision_uuid: d47f9844-f1c1-4ef7-9ad7-41132eab3a91
decision_slug: 2026-12-08-an-assumption-records-a-gap-filled-without-its-owner
title: "An Assumption records a gap filled without its owner, and its standing is computed"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-08
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T00:08:00Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: f380b5b6-3310-4dea-a305-a71944883c33, document_title: "The kernel's document kinds and their fields"}
  - {document_kind: decision, document_uuid: 63848919-76e6-4434-a8d0-80ab2f5d920d, document_title: "Spend is chosen by the group, fast mode passes only reversible contained assumptions, and a stalled step pauses"}
---

# An Assumption records a gap filled without its owner, and its standing is computed

## Challenge Statement

Agents fill gaps the standards and the request leave open, and a fill nobody recorded is a hidden choice that review cannot see. `decision:2026-11-26-the-kernel-document-kinds-and-their-fields` settles that an Assumption is sealed, that a Change lists the Assumptions it relies on, that its standing is computed, and that it pairs the gap with the test for recording it; it leaves its fields, home and checks to this Decision. Assumptions will far outnumber every other document, so their shape has to stay cheap to read and check.

## Decision

- **Fields:** `assumption_uuid`, `assumption_slug` (dated), `title`, `scope`, `assumed_on`; exactly one of `assumed_by_agent_name` and `assumed_by_member_uuid`; `gap_kind`, from `registry:gap-kinds` (`missing-requirement`, `unbridged-handoff`, `missing-standard`, `unclear-standard`); optional `answer_owned_by_member_uuid`; `permitted_by`, what lets the gap be filled without asking its owner; `ratified`, the owner's acceptance under `accept-assumption`. Sections: Gap, Assumption, Alternatives, Why Reversible and Contained.
- **Home:** `assumptions/{YYYY}/{MM}/`, in the repository of the Change that relies on it, which lists it in `relies_on_assumptions`.
- **Standing**, computed: draft without a mark; active once its owner accepts it; retired or superseded when a later Decision or standard lists it in `retires` or `supersedes`.
- **Checks:** an Assumption its owner has not accepted names what permitted it (`ASSUMPTION_GATE`); its references and the Change's `relies_on_assumptions` resolve, as every reference does.
- No expiry date: an expiry would never change an Assumption's standing.
- The rules for recording, accepting and citing one are `guideline:assumptions-objections-and-waivers` § Assumptions.

## Rationale

The record exists so that a person can see and settle a choice made in their absence, at the least cost to the agents who record many of them. Pairing the gap with the recording threshold tells an agent both when a fill matters and when it does not, so agents record what two independent agents could have done differently and skip the rest. Sealing the record and computing its standing from later records keeps one home for each fact: the Assumption says what was assumed, and the Decision that overrules or adopts it says so, with no status field to drift. The gate keeps an unaccepted Assumption from standing on nothing: until its owner accepts it, it must name the rule that let it be made, so an Assumption made outside what the group allowed fails lint. Living beside its Change keeps every reference from a Change to its Assumptions local to one repository.

**When to revisit:** when lint over Assumptions grows slow (`backlog:four-record-kinds`); when a time-limited acceptance is asked for.

## Options Considered

### Sealed, paired definition, computed standing, a gate on unaccepted ones (chosen)

**Advantages**

- One home for each fact; no stored status to keep in step.
- An Assumption made outside what the group permits is caught by lint.
- Every reference from a Change to its Assumptions resolves in one repository.

**Disadvantages**

- Reading an Assumption's standing needs the records that end it, which the index computes.

### A living Assumption with a stored status

**Advantages**

- Its standing is read from the file alone.

**Disadvantages**

- A stored status can disagree with the Decision that overruled the Assumption, and sealed records exist to prevent that.

### A list of assumptions on each Change instead of a kind

**Advantages**

- One fewer kind, and nothing to cross-reference.

**Disadvantages**

- An assumption could not be accepted, overruled or cited on its own, and a Change in force could not gain a later acceptance without being edited.

## Consequences

- The kind is declared in `document-kinds.yaml`; `registry:gap-kinds` is added; the Change gains `relies_on_assumptions`; `engine-document new assumption` writes one.
- `guardrail:hidden-choice` treats a choice recorded as an Assumption the Change relies on as recorded.
- What is deferred, each with its trigger, is listed in `backlog:four-record-kinds`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
