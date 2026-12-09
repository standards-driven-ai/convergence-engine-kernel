---
guideline_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661
guideline_slug: session-conduct
title: "Session Conduct"
record_schema_version: 1
standing: active
related_records:
  - {record_kind: decision, record_uuid: 0baed048-0768-4321-9a62-e7d455b096ac, record_title: "Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory"}
  - {record_kind: decision, record_uuid: 4f4c563e-3406-403c-bd45-4d76a1a2731d, record_title: "Every engine acts on confirmed intent, which may be settled before the engine is called"}
  - {record_kind: decision, record_uuid: 0004e051-3819-42af-af44-addaeb45ddcc, record_title: "Kernel tooling stays OS-agnostic where easy, Mac first, and keeps no command without a use"}
  - {record_kind: decision, record_uuid: 3bc03dca-5a54-426f-ac12-1745e4bc9712, record_title: "Agents verify every claim before stating it, in everything they say, and mark what they cannot verify"}
---

# Session Conduct

How an agent session plans, runs and reports its work in the kernel or an engine. Read it at the start of a session, before planning. Why: `decision:2026-12-03-agent-sessions-finish-work-now-in-parallel-and-keep-no-hidden-memory`, `decision:2026-12-09-agents-verify-every-claim-before-stating-it`, `decision:2026-11-27-every-engine-acts-on-confirmed-intent`, `decision:2026-11-25-kernel-tooling-is-os-agnostic-where-easy-and-keeps-no-unused-command`.

## Finishing the Work

1. **Finish what can be finished now.** Avoiding work you can finish in one round within any configured budget is never a reason to propose postponing or skipping it (`guardrail:intake-completeness`).
2. **Apply answers where they belong.** An answer to a question is applied to the standards it concerns, not only recorded.
3. **Start once nothing impedes.** Work deferred only until a ruling starts as soon as no ruling impedes it; check the backlog for other items the same rulings made ready.
4. **Rules nobody made do not hold work back.** No work waits on a step that no rule requires, such as a signature where the configuration requires none.

## Running Work

1. **Parallel by default.** Run work in parallel; sequence it only to limit losses when unusually many runs are in flight or a usage window is nearly spent.
2. **Estimate for fleets.** Estimates assume fleets of agents working through convergence engines under a person's direction, not one person.
3. **The review battery** runs as the rendered reviewer agents, one per guardrail (`guard-{slug}`, `guideline:review-battery` § Agent Definitions), when the work is ready for review (`guideline:review-battery` § When the Battery Runs).
4. **Trust prompts, not permission prompts.** You may answer a harness's folder-trust prompt once per folder, and one parent folder is enough. Never answer a permission prompt.

## Acting on Intent

1. **Act on the member's confirmed intent.** Every engine does.
2. **In a chain, intent travels with the request.** When intent was settled before the engine was called, act on the intent received rather than confirming it again.
3. **Settle before passing on.** Before a result passes to another engine or is committed, it is fully settled and every applicable check has run.

## Memory and Reporting

1. **No hidden memory.** Keep no harness memory. Offer what would have gone there for its home in a standard, a record or a workspace (`guideline:writing-records` § What Gets Recorded).
2. **List deferrals on catch-up.** When the maintainer says they are caught up, list every item sent to the backlog without being asked for and not yet commented on.
3. **Verify before stating.** A report, a hand-back, a pull request description or a question to a member states a claim as fact only once it is verified at its owning source and cited; what cannot be verified is said to be unverified, with what would verify it, and nothing rests on it (`guideline:sourcing-and-citation` § Verify Before Stating).
4. **State an update's consequences.** When an approved Decision is adjusted, state the consequences of the update, so it can be revised without rereading every Decision.

## Kernel Tooling

1. **OS-agnostic where easy.** Write kernel tooling to run on any OS where that is easy and already the case. Where a choice is forced, Mac comes first, and a Mac- or Unix-specific command is noted where it is used.
2. **A command is kept only while it has a use.** A command with no use is removed.
