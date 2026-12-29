---
backlog_item_uuid: 8f74e1fe-629b-4bbd-9136-9127d206f1b2
backlog_item_slug: exploratory-work-narrows-in-by-measurement
title: "Exploratory, looping work follows a standard process that measures each round and ideates when stuck, so it narrows in on a result instead of spinning"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-28
discovered_by: "The maintainer's request, 2026-12-28"
trigger: "A second kind of exploratory, looping work (beyond honing social posts) is about to start, or the maintainer asks for the process to be formalized"
concerns: [session-conduct, efficiency]
related_records:
  - {record_kind: decision, record_uuid: d517ab6a-f9d0-4432-97b9-66f1ae3e966a, record_title: "The consideration process is a kernel procedure, and models are pinned by discipline and capability grade"}
  - {record_kind: decision, record_uuid: 07fe331f-ee4b-4675-9537-a35bb80221bc, record_title: "A procedure declares its steps, and a run records each one"}
  - {record_kind: backlog_item, record_uuid: f92939ae-add9-403d-ac80-9f4bc9a407bd, record_title: "Judge whether a convergence round progressed, and raise a missed approach as a challenge"}
  - {record_kind: backlog_item, record_uuid: 80484e3c-2676-4c0b-b496-b47730ad8412, record_title: "Test whether some kinds of work need only light guardrails instead of the full review battery"}
---

# Exploratory, looping work follows a standard process that measures each round and ideates when stuck, so it narrows in on a result instead of spinning

## What

A standard process, declared once in the kernel, for work that cannot be got right in one pass and is honed in rounds: drafting and testing a piece of writing against readers, tuning a prompt or a check, searching for a design that meets a bar. Each round states what it tests, measures the result against a defined bar, keeps what moved the measure and drops what did not, and turns to deliberate ideation when progress stalls, so the work narrows in on a successful result instead of circling.

## Why It Matters

Looping work today is run ad hoc: each run invents its own bar, its own stopping rule and its own record of what was tried. Without a measure per round, a loop cannot tell progress from motion; without an ideation step, a stalled loop keeps revising the last draft. The cost is tokens spent circling, and results that depend on which session ran the loop. `procedure:consideration` decides a question once, by research, critique and a joint report; it has no rounds, no bar to converge on and no stall rule, so it does not cover this kind of work.

## Context to Resume

- **Starting point.** A post-honing loop, run on two social posts (one of ten rounds) and saved as a working process in the maintainer's private workspace on 2026-12-28, to be iterated until it is formalized. Its parts, described here without its private paths:
  - **A bar stated up front:** a rating against fixed reference items whose real performance is known; new objections fading (two rounds in a row with no new major one, the rest met or conceded); every claim true of the work, checked by a critic against the sources.
  - **One round:** two to four variants; isolated model readers, each in a fresh run that holds only what a real reader would see, offered neutrally; what each reader understood, believed and would do, with nothing pre-named; objections coded, blind where a count matters; a revision recorded with what changed and why; a rating check every few rounds and on the final candidates.
  - **Measurement:** each round names one hypothesis per variant, keeps a ledger (objection counts by code, the rating, which hypothesis held), keeps a change that moved a count or the rating and drops one that did not, and never stacks untested changes.
  - **Ideation when stuck:** after two rounds without progress on the bar, new angles are generated from the readers' own words and questions, not from the last draft; the loop changes direction or reports that it is stuck.
  - **No fixed round count:** it stops at the bar or on the stall rule.
- **What the first runs taught** (the context-tool post's report, in the same private workspace): objections regress, each mechanism added to answer one raising the next question, so a stop rule keyed only to "no new objection" may never fire; with belief at its ceiling, later rounds chose among objections rather than improving a score; one-difference arms and a rerun of one text made rounds readable; a truth check against the sources belongs before the first round and after every rewording, not at the end; rating checks were costly and did not separate close variants.
- **Related.** `backlog:judge-whether-a-round-progressed` (telling progress from stalling in a convergence run) is the measurement half of this and could be absorbed by it. `backlog:light-guardrails-by-kind-of-work` is the other item about telling kinds of work apart and treating each differently; this one is a kind of work with its own process. The maintainer's workspace also holds an idea for a questioning methodology chosen by the type and shape of work, which an ideation step could draw on.
- **Why the kernel.** The process is not writing's alone: any engine runs looping work (a check tuned against cases, a stack choice tested on briefs). The kernel already owns procedures and `procedure:consideration`; this would sit beside it, with each engine supplying its own bar, readers or measures.
- **Open:** whether it is one procedure with per-discipline bars or a pattern each engine instantiates; how a bar is declared so a run can check it; whether a stalled loop raises its missing approach as a challenge (as the related item proposes); the token budget per round.

## Intended Shape

A kernel procedure (or pattern), with a guideline beside `guideline:consideration`, whose run declares its bar and its stall rule before round one, records each round's hypothesis, measures and keep-or-drop verdict as procedure steps, runs an ideation step on a stall, and ends at the bar or with a report that it is stuck. The defined target is the post-honing loop above, generalized: the bar, the round, the ledger, keep-or-drop, ideation when stuck, and the report. The known gap meanwhile: each looping run keeps its own process in its working papers, and nothing checks that a loop measured its rounds or stopped by a rule.
