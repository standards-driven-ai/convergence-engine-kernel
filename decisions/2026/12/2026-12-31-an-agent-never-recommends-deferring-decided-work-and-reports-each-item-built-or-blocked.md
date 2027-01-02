---
decision_uuid: 5f9e08fb-8516-49c0-98b5-67442a77a9a4
decision_slug: 2026-12-31-an-agent-never-recommends-deferring-decided-work-and-reports-each-item-built-or-blocked
title: "An agent never recommends deferring decided work, and reports each item of its brief as built or blocked"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-31
concerns: [session-conduct]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z", corrected_in: [bced71adb972646ab714b5a409f2d737f8f7386b]}
extends:
  - {document_kind: decision, document_uuid: 0baed048-0768-4321-9a62-e7d455b096ac, document_title: "Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory"}
---

# An agent never recommends deferring decided work, and reports each item of its brief as built or blocked

## Challenge Statement

`guideline:session-conduct` § Finishing the Work bars postponing work that can be finished in one round, but says nothing of work a member has already decided. Agents handed decided work have recommended deferring parts of it, and have reported a brief as done without saying which items were built, which were not, and why. A member then has to reread the brief against the work to find what is missing, and decided work slips without anyone choosing that it should.

## Decision

1. **An agent never recommends deferring decided work.** Where something blocks an item, the agent names the blocker and the smallest step that clears it, takes that step where it is in its own area, and builds everything else.
2. **An agent's report marks each item of its brief as built, or as blocked**, naming for a blocked item the blocker and the smallest step that clears it.

Both are stated in `guideline:session-conduct`, § Finishing the Work and § Memory and Reporting. The kernel's and the engine template's `CLAUDE.md` point to them.

## Rationale

A decision already made is not reopened by the agent carrying it out: recommending deferral turns a ruling back into a question nobody asked. Naming the blocker and the smallest step that clears it keeps a real obstacle visible and actionable without dropping the item. A report item by item, built or blocked, lets the member see at a glance what the work delivered against what was asked, with no rereading.

A delegate takes these rules from the repository's instructions, as an identity definition adds none of its own, so `CLAUDE.md` is where they reach it.

**When to revisit:** if reports item by item grow long enough that members stop reading them, which would call for a shorter form for built items.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- Every agent's report, delegates' included, lists each brief item with its state.
- A blocked item carries its own next step, so it can be cleared without a new round of questions.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
