---
decision_uuid: 7934639c-7232-4ade-870b-862920e29611
decision_slug: 2026-12-28-an-ask-and-its-answer-are-kept-with-the-agents-own-text
title: "An ask and its answer are kept as a record holding the agent's own text"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-28
concerns: [decision-records, session-conduct]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {document_kind: decision, document_uuid: ba321dd1-142b-4a07-a463-95ee4c07a9ab, document_title: "An Assumption's overturn is kept as a mark naming the member, the agreement, its time and the Change that applies it"}
cites_decisions:
  - {document_kind: decision, document_uuid: d32bf388-83f1-419a-b777-612071c43cf5, document_title: "A live Assumption is locked, and overturning it is asked"}
  - {document_kind: decision, document_uuid: 256900df-9fc1-4c6c-a2c8-37aae6f5a225, document_title: "Measurement that costs tokens or time is an advanced opt-in"}
---

# An ask and its answer are kept as a record holding the agent's own text

## Challenge Statement

An agent asks the member who owns a gap's answer before it overturns a live Assumption, and before it fills a gap the group does not let it fill alone (`decision:2026-12-28-a-live-assumption-is-locked-and-overturning-it-is-asked`). Until now only the outcome of an ask was kept, as a mark on the Assumption (`decision:2026-12-28-an-assumptions-overturn-is-kept-as-a-mark`), and where asks themselves live was left open. Without them a later session cannot tell whether a refused overturn is being proposed again on a new fact or the same one, a member cannot be shown what changed since what they were told, an answer that accepts nothing ("I have no view") leaves no trace at all, and the agent's own view beside each ask, which is to be measured against owners' answers, has nowhere to be written. The rulings for this were given as points in the maintainer's request.

## Decision

1. **An ask is a record of its own kind**, `ask`, sealed and time-ordered, at `asks/{YYYY}/{MM}/{DD}/{slug}.md`, written by `engine-document new ask` in the repository of the work it concerns. Its § Ask holds the ask as the agent put it, in the agent's own words: the fill shown, the reasons given, the risks and costs named, the choices. It never holds the member's words.
2. **Its fields:** `asked_at`, in UTC; `written_by`, the agent that asked (`artifact-types/registry.md` § What Made a Document); `asked_member_uuid`, the owner asked; `gap_kind`; `losses_if_wrong`, the agent's judgement of the six losses for the fill it proposes; `agent_view`, four yes-or-no notes (whether the answer belongs to a person, whether the agent would have gone ahead without asking, whether the fill is easily undone, and whether it is kept contained); `shown_commit`, the commit the member is shown, where there is one; and `cites_assumptions`, the Assumptions it is about, none for a gap not yet filled.
3. **The answer is a mark**, `answered: {member_uuid, answer, stated_at}`, the answer a value of `registry:ask-answers`, written once by `engine-document answer-ask`; asking again is a new ask. It is declared `attested_by_named_member`, so where members and grants govern it counts only under the member's signed statement. Lint checks its shape and the agent's view (`ASK_ANSWERED`, `ASK_AGENT_VIEW`), and `losses_if_wrong` on an ask as on an Assumption (`LOSSES_IF_WRONG`).
4. **Kept whatever any measurement setting says.** The answer has to be recorded wherever it lives, so the ask is always written; the agent's notes are part of it. What is measured from asks is reported only for a member who turns the measure on (`assumption-asks`, `registry:measures`), and records nothing beyond the asks themselves.
5. **The overturn mark stays** on the Assumption, naming the Change that applies it; the ask names the Assumption, so each leads to the other.

## Rationale

The kernel keeps a member's acts as marks and an agent's work as records, and an ask is both: the agent's text is its work, the answer the member's act. A record of its own kind keeps the two together, findable by the context tool and checkable by lint, with the answer guarded by the signed statement that guards every mark naming a member. Keeping the agent's own text, and never the member's words, keeps what a later session needs, what was shown, while storing nothing a member said. An ask answered once and never rewritten means "asking again" is visible as a second record, which is exactly what tracking repeat asks needs. Keeping asks whatever the measurement settings say follows from what they are: the only place an answer that accepts nothing is recorded.

**When to revisit:** when asks are delivered through an interface that keeps them elsewhere, such as the steward's, so the record would repeat it; or when the agent's notes have been measured long enough to say which are worth keeping.

## Options Considered

### A record kind for asks (chosen)

**Advantages**

- One home for the agent's text, its view and the answer, read by the context tool and checked by lint.
- Repeat asks and their answers can be counted from the records themselves.

**Disadvantages**

- One more kind, template and command.
- Every ask is a file in the repository, even one answered at once.

### Keep asks inside the Assumption

**Advantages**

- No new kind.

**Disadvantages**

- A live Assumption is locked, so each ask would be an edit to a sealed record; and an ask about a gap not yet filled has no Assumption to sit in.

### Keep asks only in the session or the measurement log

**Advantages**

- Nothing written to the repository.

**Disadvantages**

- Lost with the session, or kept only for members who turn measurement on, so a refusal and a "no view" leave no record.

## Consequences

- `document-kinds.yaml` declares `ask`; `templates/documents/ask.template.md`; `registry:ask-answers`; `engine-document new ask` and `engine-document answer-ask`; lint's `ASK_ANSWERED`, `ASK_AGENT_VIEW` and `LOSSES_IF_WRONG`; the measure `assumption-asks`.
- `artifact-types/registry.md` § Ask and `guideline:assumptions-objections-and-waivers` § Assumptions describe them.
- No document changes shape, so no migration step is needed.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
