---
decision_uuid: 7809a416-d11b-4828-b8b7-6925f8afb519
decision_slug: 2027-01-02-a-pull-request-description-carries-no-open-question
title: "A pull request's description carries no open question; each goes to the ratifier in the session's report"
record_schema_version: 1
scope: repository
decided_on: 2027-01-02
concerns: [change-control, session-conduct]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-02, stated_at: "2027-01-02T03:13:07.424000Z"}
related_records:
  - {record_kind: guideline, record_uuid: d3eb6c0e-2609-44fc-aa6e-2f48a3ab4661, record_title: "Session Conduct"}
---

# A pull request's description carries no open question; each goes to the ratifier in the session's report

## Challenge Statement

A pull request's description is what a reviewer reads to judge the change, and it stays with the merged work. Sessions have put their open questions for the ratifier there, beside the work. A question in the description reaches the ratifier only when the ratifier opens the pull request, it is easily lost among the facts of the change, and once answered it leaves the description describing a state the change no longer has. A migration pull request already carries no questions (`guideline:shapes-and-migrations` § Moving the Kernel Pin, 7), but no rule said the same of every pull request, and `guardrail:decision-retrospective` still offered a question in the description as one way to record a choice.

## Decision

1. **A pull request's description carries no open question.** It states the work as facts: what was requested and what became of each ask, what changed, what awaits ratification, the checks that ran and the guard report.
2. **Each open question goes in the session's report** to whoever asked for the work, who brings it to the ratifier: with a stable ID, its context, the options, a recommendation, and the owners checked before it was asked.
3. **An answered question may be listed in the description as a fact**, with its answer applied where it belongs (`guideline:session-conduct` § Finishing the Work, 2) and the owners checked (`guardrail:intake-completeness`).

The rule: `guideline:session-conduct` § Finishing the Work, 5. It generalizes `guideline:shapes-and-migrations` § Moving the Kernel Pin, 7, which stays as the migration's own statement of it.

## Rationale

The description and the report serve different readers at different times. The description serves whoever reviews or later reads the change, so it holds what the change is. The report goes to whoever asked for the work while it is in progress, which is when a question can still change the work. A question put in the report reaches the person who can answer it, and the description never has to be rewritten once it is answered.

**When to revisit:** when the ratifier reviews questions in a place the description links to, such as a record of open questions, and wants the description to point to it.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- `guideline:session-conduct` § Finishing the Work gains point 5.
- `guardrail:decision-retrospective` no longer offers a question in the description as a way to record a choice; it names a question in the session's report. `guardrail:intake-completeness` asks that an answered question listed in the description names the owners checked. Their reviewers are rewritten by `engine-review write-reviewers`.
- `backlog:pull-request-description-template` drops its planned section of questions for the maintainer and lists answered questions instead.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
