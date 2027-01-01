---
decision_uuid: e7416f22-a65e-4bb7-a5ae-59fb06aaf800
decision_slug: 2026-12-03-a-citation-is-dated-only-where-its-source-may-change
title: "A citation carries a date only when its source is outside the repository and may change"
record_schema_version: 1
scope: repository
decided_on: 2026-12-03
concerns: [sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: guardrail, record_uuid: bdf356c7-87ce-4866-a136-874bd7d0c22b, record_title: "Reference Semantics"}
related_paths: [artifact-types/registry.md, src/convergence_engine_kernel/lint/text_checks.py]
---

# A citation carries a date only when its source is outside the repository and may change


## Challenge Statement

The kernel's only rule on dating a citation was a line of `guardrail:reference-semantics`: a citation of an outside source carries the date it was read. Nothing said how a record, a ruling or an internal document is cited, so texts dated all three: a ruling cited only by the day it was given (`guideline:repository-routing` § Selecting, Combining and Overriding Standards), and a versioned command's help output with a read date beside its version, in `.engine-review.yaml` (now the kernel's `configuration-defaults/review.yaml`). A date beside a record repeats what the record holds; a date for a ruling points at a conversation nobody can open, when a ruling should reach a repository as a record before anyone cites it; a date for an internal document does not say which of a day's versions was read, since one day can hold several versions, which a version number tells apart.

## Decision

- **A record is cited by its reference alone.** No date stands beside a `kind:slug` or a reference object; the record carries its own. `engine-lint` flags one right after it (`DATE_BESIDE_REFERENCE`).
- **A ruling is cited by the record that holds it**, a Decision or a ruling, never by the date of a conversation. A ruling reaches a repository as a record.
- **An internal document that changes is cited by version**, or by commit where it has none.
- **An external source that may change carries the date it was read.** One that cannot change in what is cited (a release named by its version, a fixed commit) needs no date.

The rule's home is `artifact-types/registry.md` § Citing Sources.

## Rationale

A date earns its place only where nothing else says which state of the source was read. A record's own date fields, a version and a commit each say it exactly; a read date is the only marker an outside page offers. A ruling held only in a conversation cannot be opened, checked or superseded, so it is recorded before it is cited.

**When to revisit:** when outside sources offer stable versions often enough that a read date adds nothing, or when the check flags a date that is not a citation's.

## Options Considered

### A date only where the source is outside and may change (chosen)

**Advantages**

- Every citation names exactly the state that was read, by the most precise marker it has.
- Records stay free of dates that drift from the record's own.

**Disadvantages**

- Rulings stated in conversation must be recorded before a repository cites them.

### A read date on every citation

**Advantages**

- One rule, simple to state.

**Disadvantages**

- Repeats a record's own date and cannot tell apart two versions of one day.

### Leave citations of records and rulings to judgement

**Advantages**

- No change.

**Disadvantages**

- Rulings stay reachable only through conversations, and texts keep dating records.

## Consequences

- `guardrail:reference-semantics` checks a read date only for an outside source that may change.
- Texts that cite a ruling only by its conversation are listed for the maintainer, who records each as a Decision or ruling; until then they stand as written.
- Sealed Decisions are not edited for this rule: each is itself the record of the rulings its Challenge Statement narrates.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
