---
decision_uuid: 0d7d799c-a24d-4504-9ed7-043ea17d9ef5
decision_slug: 2026-12-15-the-review-battery-is-never-cut-short-and-waits-at-its-third-run
title: "The review battery is never skipped or cut short to save budget, and at its third run it warns and waits"
record_schema_version: 1
scope: repository
decided_on: 2026-12-15
concerns: [guardrails, efficiency, session-conduct]
decision_form: directive
related_records:
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
  - {record_kind: decision, record_uuid: 1713ae1b-36f2-4818-a690-679ececbab22, record_title: "A re-run of the review battery after fixes reviews only what the fixes changed"}
---

# The review battery is never skipped or cut short to save budget, and at its third run it warns and waits

## Challenge Statement

The review battery is the costliest check a change meets: one reviewer per selected guardrail, each reading the review context and the hunks its checklist needs (`guideline:review-battery` § The Review Battery). That cost is a standing temptation for a session working to a budget: to skip the battery, to leave a guardrail out, to stop a reviewer early, or to report a narrowed run as if it were whole. Each of these lets a change merge with findings no one looked for, which is the failure the battery exists to prevent. The guideline already said a run that did not cover the final diff is partial, never a pass, but it did not say that budget is never a reason to make it so.

The opposite failure also occurs. When fixes keep bringing in new findings, a session can loop, running the battery again and again over the same work at full cost each time, or give up and quit with findings unreported. Neither tells the maintainer that something is amiss. This Decision takes three runs as the norm for one request, the first and two re-runs over the fixes (`decision:2026-12-09-a-re-run-of-the-battery-reviews-only-what-the-fix-changed`); that is the directive's premise, not a measurement, and the run logs (`guard-log/`) are where it can be checked. Needing more is treated as meaning the fixes are bringing in what they fix, the request is not settled, or a guardrail and a standard disagree, and each of those needs the maintainer, not another run.

## Decision

1. **The battery is never skipped or cut short to save budget.** It runs whenever `guideline:review-battery` § When the Battery Runs says it runs, and each run covers every selected, applicable guardrail over its diff. A run that did not is reported as partial, whatever the reason.
2. **At its third run over the same work, the battery warns and waits.** When the third run over the same request on the same branch still finds anything that sends work back, the session warns the maintainer, says why the battery is still finding issues and what it would change next, and waits for the maintainer's input. It does not start a fourth run on its own, and it does not quit leaving the findings unreported.
3. **Three runs is the norm, not a cap the maintainer cannot lift.** The maintainer may direct more runs, a change of approach, or a waiver.

How to run it: `guideline:review-battery` § When the Battery Runs; the `review-battery` skill's Gate step.

## Rationale

The perspective that decided it is that the battery's cost is controlled by what it reviews, never by whether it reviews. The kernel already narrows a re-run to what the fixes changed and selects only the guardrails a diff touches; those keep the cost in proportion to the work without losing a finding. Skipping or cutting a run short saves the same tokens by losing exactly what the battery is for, so budget is never a reason to do it.

The third-run rule turns a loop into a question. A session that keeps finding issues after two rounds of fixes has information the maintainer lacks: which findings recur, and why the fixes do not settle them. Warning and waiting puts that before the maintainer at the point where a person's judgment is cheaper than more runs, while quitting would hide it and looping would spend budget without converging. The rule fails closed: the session stops spending and asks, and nothing merges meanwhile, since the gate still holds every open violation.

**When to revisit:** when run logs show many requests reaching a third run with findings the maintainer then waives as noise, which would point at a guardrail to reshape rather than a limit to change; or when they show requests routinely needing four or more runs for good reason.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:review-battery` § When the Battery Runs states both rules.
- The `review-battery` skill's Gate step says a run is never skipped or cut short to save budget, and that at the third run over the same work the session warns the maintainer and waits.
- A session counts the runs from the branch's run logs (`guideline:review-battery` § Run Log): the last whole run (one with no `reviewed_since`) and each later re-run. A log records the branch, not the request, so a branch carrying more than one request counts them together. No tool counts them yet (`backlog:battery-reports-its-run-number`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
