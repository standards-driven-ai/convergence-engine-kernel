---
guideline_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661
guideline_slug: session-conduct
title: "Session Conduct"
record_schema_version: 2
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 0baed048-0768-4321-9a62-e7d455b096ac, record_title: "Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory"}
  - {record_kind: decision, record_uuid: 4f4c563e-3406-403c-bd45-4d76a1a2731d, record_title: "Every engine acts on confirmed intent, which may be settled before the engine is called"}
  - {record_kind: decision, record_uuid: 0004e051-3819-42af-af44-addaeb45ddcc, record_title: "Kernel tooling stays OS-agnostic where easy, Mac first, and keeps no command without a use"}
  - {record_kind: decision, record_uuid: 784ebe60-98d3-47a9-aadb-5cba8b0af0c5, record_title: "Every new name gets a naming pass before it is committed"}
  - {record_kind: decision, record_uuid: 7809a416-d11b-4828-b8b7-6925f8afb519, record_title: "A pull request's description carries no open question; each goes to the ratifier in the session's report"}
  - {record_kind: decision, record_uuid: c7c91933-eecf-42f1-a713-415eb2d4257f, record_title: "No record, commit message or pull request description quotes a member"}
---

# Session Conduct

How an agent session plans, runs and reports its work in the kernel or an engine. Read it at the start of a session, before planning. Why: `decision:2026-12-03-agent-sessions-finish-work-now-in-parallel-and-keep-no-hidden-memory`, `decision:2026-11-27-every-engine-acts-on-confirmed-intent`, `decision:2026-11-25-kernel-tooling-is-os-agnostic-where-easy-and-keeps-no-unused-command`.

## Finishing the Work

1. **Finish what can be finished now.** Avoiding work you can finish in one round within any configured budget is never a reason to propose postponing or skipping it (`guardrail:intake-completeness`).
2. **Apply answers where they belong.** An answer to a question is applied to the standards it concerns, not only recorded.
3. **Start once nothing impedes.** Work deferred only until a ruling starts as soon as no ruling impedes it; check the backlog for other items the same rulings made ready.
4. **Rules nobody made do not hold work back.** No work waits on a step that no rule requires, such as a signature where the configuration requires none.
5. **Questions go in the report, never in the description.** A pull request's description carries no open question: it states what was requested and what became of each ask, what changed, what awaits ratification, the checks and the guard report. Each open question goes in the session's report to whoever asked for the work, with a stable ID, its context, the options, a recommendation and the owners checked first; once answered, it may be listed in the description as a fact. Why: `decision:2027-01-02-a-pull-request-description-carries-no-open-question`.
6. **Commit messages and descriptions quote no member.** A commit message or a pull request description states a ruling in its own words and cites the record that holds it, with its mark's time, as a record does (`guideline:writing-records` § Every Record). Why: `decision:2027-01-02-no-record-commit-message-or-pull-request-description-quotes-a-member`.

## Naming

Every new command, tool, option, field, record kind, registry and standard type gets a naming pass before it is committed. The pass checks that the name describes itself, so a reader needs neither its author nor a glossary; that it is precise, naming exactly that thing and what it is rather than what should happen; that it is concise, with no word that adds nothing; and that it carries no vendor, product or transport name, outside a field that records provenance. A name that fails is renamed before the commit, not explained around. Why: `decision:2026-12-15-every-new-name-gets-a-naming-pass-before-it-is-committed`.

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
3. **State an update's consequences.** When an approved Decision is adjusted, state the consequences of the update, so it can be revised without rereading every Decision.

## Kernel Tooling

1. **OS-agnostic where easy.** Write kernel tooling to run on any OS where that is easy and already the case. Where a choice is forced, Mac comes first, and a Mac- or Unix-specific command is noted where it is used.
2. **A command is kept only while it has a use.** A command with no use is removed.
