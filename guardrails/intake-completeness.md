---
guardrail_uuid: ece09fb1-77da-42ed-b88f-c8bf5d7605e3
guardrail_slug: intake-completeness
title: "Intake Completeness"
record_schema_version: 1
standing: active
review_pass: checklist
enforces:
  - {record_kind: decision, record_uuid: 0baed048-0768-4321-9a62-e7d455b096ac, record_title: "Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory"}
---

# Intake Completeness

Does the description account for every request the change was asked to carry out?

## Checklist

- The draft pull request description restates what was requested and lists each separate ask with its state: `done`, or `deferred` with the ratifier's agreement and the backlog item that keeps it.
- Each ask marked `done` is carried out in the diff, in full: a `done` the diff shows only partly done is a `violation`.
- Each deferral names a backlog item that exists in the diff or the repository.
- Avoiding work an agent can finish in one round within any configured budget is never a reason to propose postponing or skipping it. A deferral or skip proposed for that reason is a `violation` (`decision:2026-12-03-agent-sessions-finish-work-now-in-parallel-and-keep-no-hidden-memory`).
- Questions the session asked the ratifier, answered and listed in the description, name the owners it checked first; a question an existing owner answers is under-research. An open question in the description is a finding: it belongs in the session's report (`guideline:session-conduct` § Finishing the Work, 5).

## Findings

Per `pattern:review-findings`. A missing, partial or unbacked entry is `violation`. The guardrail checks the description; it never re-derives the requests from the session.
