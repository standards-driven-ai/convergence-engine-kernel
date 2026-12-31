---
guideline_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661
guideline_slug: session-conduct
title: "Session Conduct"
document_schema_version: 4
standing: active
governed_by:
  - {document_kind: decision, document_uuid: 0baed048-0768-4321-9a62-e7d455b096ac, document_title: "Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory"}
  - {document_kind: decision, document_uuid: 4f4c563e-3406-403c-bd45-4d76a1a2731d, document_title: "Every engine acts on confirmed intent, which may be settled before the engine is called"}
  - {document_kind: decision, document_uuid: 0004e051-3819-42af-af44-addaeb45ddcc, document_title: "Kernel tooling stays OS-agnostic where easy, Mac first, and keeps no command without a use"}
  - {document_kind: decision, document_uuid: f786046c-8cd6-4575-b570-348b4993ef6c, document_title: "An agent asks when it cannot tell whether a gap is the standard's or the tool's", backs_section: "Standards and Tools"}
  - {document_kind: decision, document_uuid: 95e60498-bf97-4e93-ad1e-639354733694, document_title: "Questions belong to the session that raised them; the steward, or an engine worked with directly, brings them to the right member, and interfaces bridge sessions to a common view", backs_section: "Questions"}
  - {document_kind: decision, document_uuid: 5f9e08fb-8516-49c0-98b5-67442a77a9a4, document_title: "An agent never recommends deferring decided work, and reports each item of its brief as built or blocked", backs_section: "Finishing the Work"}
  - {document_kind: decision, document_uuid: 5f9e08fb-8516-49c0-98b5-67442a77a9a4, document_title: "An agent never recommends deferring decided work, and reports each item of its brief as built or blocked", backs_section: "Memory and Reporting"}
---

# Session Conduct

How an agent session plans, runs and reports its work in the kernel or an engine. Read it at the start of a session, before planning. Why: `decision:2026-12-03-agent-sessions-finish-work-now-in-parallel-and-keep-no-hidden-memory`, `decision:2026-11-27-every-engine-acts-on-confirmed-intent`, `decision:2026-11-25-kernel-tooling-is-os-agnostic-where-easy-and-keeps-no-unused-command`.

## Finishing the Work

1. **Finish what can be finished now.** Avoiding work you can finish in one round within any configured budget is never a reason to propose postponing or skipping it (`guardrail:intake-completeness`).
2. **Apply answers where they belong.** An answer to a question is applied to the standards it concerns, not only recorded.
3. **Start once nothing impedes.** Work deferred only until a ruling starts as soon as no ruling impedes it; check the backlog for other items the same rulings made ready.
4. **Rules nobody made do not hold work back.** No work waits on a step that no rule requires, such as a signature where the configuration requires none.
5. **Decided work is never deferred.** Never recommend deferring work a member has decided. Where something blocks an item, name the blocker and the smallest step that clears it, take that step if it is in your area, and build everything else (`decision:2026-12-31-an-agent-never-recommends-deferring-decided-work-and-reports-each-item-built-or-blocked`).

## Running Work

1. **Parallel by default.** Run work in parallel; sequence it only to limit losses when unusually many runs are in flight or a usage window is nearly spent.
2. **Estimate for fleets.** Estimates assume fleets of agents working through convergence engines under a person's direction, not one person.
3. **The review battery** runs as the rendered reviewer agents, one per guardrail (`guard-{slug}`, `guideline:review-battery` § Agent Definitions), when the work is ready for review (`guideline:review-battery` § When the Battery Runs).
4. **Trust prompts, not permission prompts.** You may answer a harness's folder-trust prompt once per folder, and one parent folder is enough. Never answer a permission prompt.

## Standards and Tools

1. **Tools follow standards.** What a tool does not support yet is a gap in the tool, never a reason to change a standard. Fix or extend the tool in the repository that owns it (`guideline:repository-routing`), and record the gap until then.
2. **Ask when in doubt.** When you cannot tell whether a gap belongs to the standard or to the tool, ask the person directing the work, stating the gap and the options, rather than choosing for yourself. A standard found wrong on its merits is still changed, by its own review, never to fit a tool.

## Questions

1. **A question belongs to its session.** A session holds each question it raises, with its full context, and asks it there until it is answered.
2. **The steward brings questions to the appropriate member**, and so does an engine a member works with directly.
3. **Interfaces bridge sessions to a common view.** The planned graphical interface, and the others shared fleets of agents use, gather what sessions raise so the group sees it in one place (`backlog:session-outputs-reach-the-group-through-any-interface`); the questions stay with their sessions.
4. **Pull request descriptions carry no questions.**

## Acting on Intent

1. **Act on the member's confirmed intent.** Every engine does.
2. **In a chain, intent travels with the request.** When intent was settled before the engine was called, act on the intent received rather than confirming it again.
3. **Settle before passing on.** Before a result passes to another engine or is committed, it is fully settled and every applicable check has run.

## Memory and Reporting

1. **No hidden memory.** Keep no harness memory. Offer what would have gone there for its home in a standard, a document or a workspace (`guideline:writing-documents` § What Gets Recorded).
2. **List deferrals on catch-up.** When the maintainer says they are caught up, list every item sent to the backlog without being asked for and not yet commented on.
3. **Report each item as built or blocked.** A report marks every item of its brief as built, or as blocked, naming the blocker and the smallest step that clears it.
4. **State an update's consequences.** When an approved Decision is adjusted, state the consequences of the update, so it can be revised without rereading every Decision.

## Kernel Tooling

1. **OS-agnostic where easy.** Write kernel tooling to run on any OS where that is easy and already the case. Where a choice is forced, Mac comes first, and a Mac- or Unix-specific command is noted where it is used.
2. **A command is kept only while it has a use.** A command with no use is removed.
