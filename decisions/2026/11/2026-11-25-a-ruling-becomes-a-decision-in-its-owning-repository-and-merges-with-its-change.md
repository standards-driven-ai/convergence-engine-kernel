---
decision_uuid: e955fc7d-8a0c-4518-9eb7-0a68a63a5535
decision_slug: 2026-11-25-a-ruling-becomes-a-decision-in-its-owning-repository-and-merges-with-its-change
title: "A ruling becomes a Decision in the repository that owns it, carries the options weighed, and merges with its change"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-25
concerns: [decision-records, sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
---

# A ruling becomes a Decision in the repository that owns it, carries the options weighed, and merges with its change

## Challenge Statement

Rulings are made in conversation, across the kernel, the standards repository, the engines and the workspaces. A ruling that stays in the conversation, or is kept in a separate ledger outside the engines, is out of reach of the engines that need it, and the practice would not carry over when the work is open-sourced. A Decision written after its change merges arrives late or not at all, leaving a change on `main` with no recorded basis. A consideration's back-and-forth, if it is not captured, loses the options a later overturn would weigh. And when something is left out of a document with no reason given, a reader cannot tell a deliberate omission from a loss.

## Decision

- A ruling is recorded as a Decision in the repository that owns its subject, in the usual way Decisions are written. No separate ledger of rulings is kept outside the system.
- Each Decision drawn from a session's rulings goes to the repository that owns its subject, not to a member's personal workspace by default.
- The options and arguments of a consideration become the Options Considered of the Decisions it informs. Where they were not captured as the work went, they are recovered from the session's transcript before the Decision merges.
- A Decision merges with the change it rules, never as a follow-up.
- Anything withheld from a document carries the reason it was withheld.
- **A Decision declares its form**, in `decision_form`: `weighed`, a choice among courses whose Options Considered sets out each with its advantages and disadvantages, or `directive`, an instruction a member gave with no alternative weighed. A Decision that states no form is `weighed`. A directive's Options Considered holds exactly one line, `No alternative was weighed: this Decision records a directive.`, and no option is invented to fill it. An instruction given after two or more courses were compared is `weighed`.
- **The standing rule a ruling sets goes in the guideline for its subject**, as a line backed by the Decision, so that agents read the rule where they read every rule on that subject. Wording a ruling forbids goes to the repository's `forbidden_terms`, with its replacement; goals, deadlines and one-time tasks inside a ruling go to the documents that hold those.

## Rationale

A ruling is only useful where the work that must follow it can find it. Decisions are the system's own record of rulings, so writing each ruling as a Decision in the repository that owns its subject gives it one home that the engines read, that travels with the work, and that is the same practice whether the repositories are private or open source. A ledger outside the engines, or a member's personal workspace, would offer one place to look at the cost of a second home that the engines never read and that drifts from the records.

Merging a Decision with its change means a change never exists on `main` without its basis, and the reviewer of the change reviews the reasoning in the same place, with the change's context at hand. A follow-up Decision trades that for a faster merge, and in practice tends to arrive late or never.

The options a consideration weighed are what a later reader needs when circumstances change and the ruling is reconsidered; they are valuable, so they become the Decision's Options Considered rather than being lost with the conversation. A stated reason for anything withheld serves the same reader: it tells a deliberate omission from an oversight.

Most rulings are instructions rather than choices among courses, and most mix several things: a standing rule, an act of instructing, sometimes forbidden wording or a deadline. Each part has one home. The rule belongs in the guideline for its subject, because that is where agents read rules; the act belongs in a sealed, signed record, so that a later reader can find what was instructed and when. A Decision already is that record, so no second sealed kind is needed. What a plain Decision cannot do is tell a reader or a check whether it honestly had one course or lost its options: a Decision with one option looks the same either way, and the rule that options are written out in full would either flag every instruction or teach reviewers to ignore the flag. Declaring the form fixes that at the cost of one field: a check holds a weighed Decision to its options and a directive to its fixed line, and a reader or a tool can list instructions apart from choices without opening each record. Without a declared form, instructions tend to be written straight into a guideline and the sealed record is the part that gets skipped.

**When to revisit:** if a kind of ruling turns out to have no owning repository; if directives come to need a typed payload of their own, such as a release condition, that a Decision cannot carry.

## Options Considered

### Decisions in the owning repository, merged with their change (chosen)

**Advantages**

- One home per ruling, inside the system the engines already read, so every engine that needs a ruling finds it where it works.
- The practice is the usual way of writing Decisions, so it carries over unchanged to the open-source work.
- A change never lands without its basis, and the change and its reasoning are reviewed together.
- The options a consideration weighed stay with the ruling, ready for a later overturn.

**Disadvantages**

- A ruling about several repositories needs a Decision in each owner, or a shared home.
- Writing the Decision before the change merges adds work to every change that rests on a ruling.

### A ruling ledger outside the engines

**Advantages**

- One place to look for every ruling across all repositories.

**Disadvantages**

- It sits outside the system: engines do not read it, so a ruling there does not govern their work.
- It does not carry over to the open-source work.
- It gives each ruling a second home that drifts from the records.

### Decisions written after their change merges

**Advantages**

- The change merges sooner, and the Decision can be written with hindsight.

**Disadvantages**

- The Decision arrives late or never, and meanwhile `main` holds a change with no recorded basis.
- The reviewer of the change cannot see its reasoning, and the reviewer of the later Decision no longer has the change's context.

### Rulings kept in a member's personal workspace

**Advantages**

- One place under the member's own control.

**Disadvantages**

- A ruling about the kernel or an engine belongs to that repository; the engines and the open-source work cannot rely on a personal workspace.
- A workspace holds a person's or group's own content, not standards or rulings meant for others (`guideline:repository-routing` § Where a Change Belongs).

### A Decision declares its form, `weighed` or `directive` (chosen)

**Advantages**

- No new kind; a ruling is still a Decision in the repository that owns its subject.
- A reader and a tool can list instructions apart from choices without opening each record.
- Review checks know which form to hold a record to, so an honest one-course Decision is told from one whose options went missing.
- An instruction given after a comparison is clearly a weighed Decision.

**Disadvantages**

- One more field on Decisions, a branch in the template and a branch in the section check.
- The Decision template and the writing guideline must admit the directive form.
- The instruction's own words are still not quoted, since a Decision never quotes a member.

### An ordinary Decision whose Options Considered holds the chosen course alone

**Advantages**

- No new kind and no new field; passes lint as it stands.

**Disadvantages**

- Most instructions become a Decision with one option, which strains a kind that carries the options weighed.
- A reader or a check cannot tell a weighed choice from an instruction without opening it, so thin options are either flagged on every instruction or no longer flagged at all.

### A `directive` kind: sealed, signed and dated, with its subject, cited by the guideline

**Advantages**

- Keeps "Decision" for choices with options.
- Instructions sort cleanly into it.
- Could carry a typed payload, such as forbidden wording or a release condition, without widening the Decision.

**Disadvantages**

- A second sealed kind that differs from a Decision by one section, against the standard's first test that a kind that exists is used first.
- A rule can end up stated in both a directive and a guideline unless one only cites the other.

## Consequences

- Working papers and digests are not homes for rulings; what they hold of value moves into documents before they are removed.
- A pull request that rests on a ruling carries its Decision.
- The Decision kind gains `decision_form`, its template a directive branch, and the section check holds each form to its Options Considered.
- `guardrail:ruling-conformance` checks new content against the Decisions in force and the guidelines they back.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
