---
decision_uuid: 559cbc59-43c8-447a-92b3-f8fe5d4b7981
decision_slug: 2026-12-05-foundation-work-may-edit-decisions-and-kept-evidence
title: "Until release, foundation work may edit Decisions and kept evidence to match changed structure and names"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-05
concerns: [decision-records, change-control]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: 35d6fff1-5bac-485c-bf4f-b581f36f7e68, document_title: "Later documents supersede, revise, extend or retire earlier ones, and a supersession accounts for every reviser and extender"}
---

# Until release, foundation work may edit Decisions and kept evidence to match changed structure and names

## Challenge Statement

A Decision is sealed: once in force, it changes only through a later Decision. While the foundation is laid before the first release, document structure and names change often (document header, slugs, check names, posture), and sealed Decisions would otherwise go on citing structures and names that never ship. Evidence kept long term, such as trial results and review logs, has the same problem: under old names, a later reader cannot recognize what it refers to without a list of old names, and such a list would need maintaining for names that may never change again. Commits cite an allowance to edit both, and agents have stopped to ask whether each edit needs a new one, but no record states the allowance or when it ends.

## Decision

- A Decision not yet merged to the default branch is not sealed and needs no allowance: it is edited in place and marked again (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`). This allowance is for merged Decisions.
- Until the first release, Decisions may be edited in place to bring their structure and names up to date with changes made during the foundation work. No new allowance is needed for each such edit.
- Evidence kept long term (trial results, review logs) may be edited where names change, so it uses the terms that ship and needs no list of old names.
- The allowance ends at the first release. After it, a sealed Decision changes only through a later Decision.

## Rationale

Sealing protects readers who rely on a record's exact text. Before release nobody outside the group relies on it, and the repositories' history is reset when they are released fresh, so a later Decision for each structural edit would add records that only restate a rename, then be cleared anyway. Editing in place gives the released records one structure and the names that ship, at the cost of an edit's reason living only in its commit message, which is acceptable for edits that change no ruling. Evidence kept long term follows the same logic for a different reader: a later reader recognizes what evidence refers to only if it uses current names, and keeping old names would need a list of renames maintained indefinitely. Stating the allowance once, with its end, also stops sessions pausing to ask whether each edit needs a fresh one, and keeps the exception from outliving the foundation work it exists for.

**When to revisit:** at the first release, when the allowance ends.

## Options Considered

### Edit in place until release (chosen)

Decisions and kept evidence are edited in place to match changed structure and names, until the first release.

**Advantages**

- Released records use one structure and the shipped names.
- Evidence kept long term stays recognizable to later readers without a list of old names to maintain.
- No session waits to ask for a new allowance before each such edit.
- The allowance has a stated end, so the sealed rule returns in full at release.

**Disadvantages**

- An edit's reason lives only in its commit message.
- Until release, a Decision's text is not fixed, so a reader comparing two points in time must look at the history.

### A later Decision for every structural edit

Keep the sealed rule without exception, and record each rename or restructure as a revising Decision.

**Advantages**

- Keeps the sealed rule without exception.

**Disadvantages**

- Many records that only restate a rename, cleared anyway when history is reset at release.
- Each edit waits on a Decision and its ratification, slowing foundation work.

### Keep old names in evidence, with a list of renames

Leave kept evidence as it was written and maintain a mapping from old names to new.

**Advantages**

- Evidence stays exactly as produced.

**Disadvantages**

- A reader must consult the list to recognize what the evidence refers to.
- The list must be maintained for names that may never change again.

## Consequences

- Edits made under this allowance say so in their commit message.
- The fresh repositories at release start from the edited records.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
