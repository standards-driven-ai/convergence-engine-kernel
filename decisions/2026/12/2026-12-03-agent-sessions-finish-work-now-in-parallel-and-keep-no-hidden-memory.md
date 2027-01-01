---
decision_uuid: 0baed048-0768-4321-9a62-e7d455b096ac
decision_slug: 2026-12-03-agent-sessions-finish-work-now-in-parallel-and-keep-no-hidden-memory
title: "Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-03
concerns: [session-conduct, efficiency]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_decisions:
  - {document_kind: decision, document_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, document_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
---

# Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory

## Challenge Statement

During the foundation work, agent sessions repeated the same habits and had to be corrected several times: work deferred that could have been done in the same round, sometimes by choosing an option only because it meant less work; answers on standards recorded but not written into the standards they concerned; work left waiting after the rulings it waited on were made; runs kept in sequence after the reason for it passed; effort estimated as one person's; harness memory holding rules nobody else could see; and a scaffold line that held work back for a signing rule nobody had made. Each correction cost a round trip and the time spent waiting on it. The corrections were applied case by case; one, about deferring work, reached a guardrail line with no citation. None states the rule with its reasons.

## Decision

- **Finish what can be finished now.** Avoiding work an agent can finish in one round within any configured budget is never a reason to propose postponing or skipping it. Answers the maintainer gives are applied to the standards they concern, not only recorded.
- **Build once nothing impedes.** Work deferred only until a ruling is made starts as soon as no ruling impedes it, and a quick backlog check finds other items made ready by the same rulings.
- **Parallel by default.** Runs go in parallel; they are sequenced only to limit losses when unusually many are in flight or a usage window is nearly spent.
- **Estimates** are made for fleets of agents working through growing convergence engines under a person's direction, not for one person.
- **No hidden memory.** Agents keep no harness memory. What would have gone to memory is offered to the maintainer for its home in a standard, a document or a workspace.
- **Rules nobody made do not hold work back.** Signing starts at launch; until then no work waits on it.
- **Trust prompts.** An agent may answer a harness's folder-trust prompt once per folder; one parent folder is enough. This does not extend to permission prompts.
- **Deferrals are listed on catch-up.** When the maintainer says they are caught up, the agent lists every item that went to the backlog without the maintainer asking for it and that the maintainer has not commented on yet.
- **Updated Decisions state their consequences.** When an approved Decision is adjusted, the agent states the consequences of the update, so the maintainer can revise without rereading every Decision.
- **The review battery** runs as general-purpose agents, each given one guardrail definition, when the pull requests are ready to merge, not before.

How each rule is applied: `guideline:session-conduct`.

## Rationale

Every rule here serves one aim: no round trip, wait or surprise that the work does not need. The person directing the work is the scarcest resource in it, and agents are not; time spent waiting for another round on something an agent could have finished, or on a correction already given, is the largest avoidable cost. Most of the rules remove such waits. Work an agent can finish within budget is finished, not proposed for later, and avoiding work is never a reason to choose one option over another, including a name. An answer on a standard is written into that standard, since recording it without applying it only creates another round. Work waiting on rulings starts once they are made, and the same rulings are checked against the backlog so that other ready work is not left waiting. Runs go in parallel to move as quickly as possible; sequencing was a precaution for one unusually large batch, to limit wasted effort, not a standing practice. Estimates follow the same reality: the work is done by fleets of agents directed by a person, so estimates made for one person misjudge it, and planning around them would cut back foundation work that is worth doing carefully.

The remaining rules keep the documents the only source of direction, so that results do not vary for reasons nobody can see. Harness memory is persistent context the person directing the work is not aware of: an instruction meant for one moment can keep applying after the session closes, entries can come to conflict over time, and results can differ between one machine, a new machine and another person running the same engine. That is needless variance, the very thing standards exist to remove, so whatever would have gone to memory is offered for its home in a standard, a document or a workspace, where it is visible and reviewed. A rule nobody made, such as waiting on signing, is the same problem in a scaffold line, and is dropped. Listing unrequested deferrals at catch-up, and stating the consequences of an updated Decision, keep what agents decided alone in view, so a change can be revised without rereading everything. The trust-prompt rule lets runs proceed without asking about each folder, while permission prompts, which guard what an agent may do, stay with a person. The battery waits until the pull requests are ready to merge, because a run on work still changing would have to be repeated.

**When to revisit:** when a usage limit makes parallel runs lose more than they gain; when the battery's runner is replaced by dedicated reviewers.

## Options Considered

### State the rules once, as one Decision (chosen)

Each recurring correction becomes a stated rule with its reasons, carried to every engine.

**Advantages**

- Each correction is made once, and no new session repeats the habit it corrects, so the person directing the work stops spending rounds on the same points.
- The guardrail line that reports avoided work as a violation has a source to cite.
- Rules that used to live in harness memory become visible and reviewable, removing variance between machines and people.
- Work moves faster: finished in the round it can be, started as soon as nothing impedes it, run in parallel.

**Disadvantages**

- Several small rules share one record, so a change to one revises a record that holds others.

### Leave each correction in the conversation

Correct each habit when it appears.

**Advantages**

- No record to write.

**Disadvantages**

- The same corrections recur in every new session, each costing a round trip and the wait for it.
- Nothing cites the guardrail line, and the reasons are lost.

### Keep the corrections in harness memory

Let the harness remember each correction for later sessions.

**Advantages**

- Later sessions on the same machine would follow the corrections without a record.

**Disadvantages**

- Memory is context the person directing the work cannot see, and it can carry a short-term instruction past the session it was meant for.
- Entries can conflict with each other over time and with the standards.
- Results vary between machines and between people running the same engine.

## Consequences

- `guardrail:intake-completeness` reports a deferral proposed only to avoid work as a violation, citing this Decision.
- `guideline:session-conduct` states these rules for every kernel session; the engine scaffold does not yet carry them to engines.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
