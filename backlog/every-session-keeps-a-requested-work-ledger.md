---
backlog_item_uuid: 1c6f2c25-e9dd-45ea-887b-dd6e34eea3d5
backlog_item_slug: every-session-keeps-a-requested-work-ledger
title: "Every session keeps a requested-work ledger, as kernel conduct in every engine"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [improvement]
discovered_on: 2027-01-02
discovered_by: "A review of where the career engine's requested-work ledger belongs"
trigger: "When the career engine's kernel migration begins, since it would otherwise carry the ledger as its own conduct; or when a second engine or the steward writes asks to a ledger"
concerns: [session-conduct]
related_records:
  - {record_kind: decision, record_uuid: 0baed048-0768-4321-9a62-e7d455b096ac, record_title: "Agent sessions finish work they can finish now, run in parallel, and keep no hidden memory"}
  - {record_kind: guardrail, record_uuid: ece09fb1-77da-42ed-b88f-c8bf5d7605e3, record_title: "Intake Completeness"}
---

# Every session keeps a requested-work ledger, as kernel conduct in every engine

## What

The career engine holds a requested-work ledger as its own conduct. Every session breaks each message into its separate asks before working, and keeps a ledger of everything asked for or reasonably expected, including implied end-to-end legs and the session's own promises. It fulfils every entry, and stops short only when blocked. An entry is deferred only with the member's agreement and a backlog item. A direction to record an idea is that agreement. An entry only the merge of its own pull request completes is deferred to the merge. The pull request description reports each entry's fulfilment. The rules are the career engine's Decisions `career-development-convergence-engine` `decisions/framework-2026-11-22-requested-work-ledger.md` ("Every request is broken down, fulfilled in full, and tracked in a ledger", 2c284ed0-b55e-4797-ace3-f6ae7839e770), `career-development-convergence-engine` `decisions/framework-2026-11-22-recording-an-idea-agrees-to-defer-it.md` ("A direction to record an idea is agreement to defer it", 2557e52c-1ec5-4324-bab3-9a5a4d5e7edc) and, newest, `career-development-convergence-engine` `decisions/framework-2027-01-02-an-entry-the-merge-completes-is-deferred-to-the-merge.md` ("A ledger entry the merge itself completes is deferred to the merge", e5efcf84-fba9-4d8d-9db2-9b7cd61b565d). The first two were read on its default branch and the third on its branch `standards/ledger-deferred-to-the-merge`, on 2027-01-02. A reference object cannot name a record in another repository, only one in another workspace, so they are cited by repository and path.

None of this is specific to career work. It belongs in the kernel, as conduct for every session in every engine.

## Why It Matters

Other engines do not inherit the ledger, so a session in them can drop an implied leg or a promise it made without any rule naming the loss. The kernel checks only the end of it: `guardrail:intake-completeness` asks that the description list each ask as `done`, or `deferred` with agreement and a backlog item. What the guardrail checks has no rule saying how a session builds the list. The steward separates a request into asks and routes them (`steward-convergence-engine` `guidelines/reception-and-the-request-log.md`), but keeps no ledger of their fulfilment. So one request is broken down twice, in two shapes, by the steward and by the engine session that works it.

## Context to Resume

- Where it came from: the career engine's ledger Decisions above. The newest one, on the entry a merge completes, is on that engine's branch `standards/ledger-deferred-to-the-merge`, not yet on its default branch.
- The kernel's nearest rules: `guideline:session-conduct` § Finishing the Work and `guardrail:intake-completeness`, grounded in `decision:2026-12-03-agent-sessions-finish-work-now-in-parallel-and-keep-no-hidden-memory`. Also `backlog:pull-request-description-template`, whose Requested section would carry the ledger's entries.
- Options considered: keep it in the career engine (rejected: every engine needs it); a standard module that engines select (rejected: conduct every session owes is kernel conduct, not a choice); the kernel (recommended).
- The career engine's Decisions are framework-scoped, and it is waiting on its kernel migration, under its own Decision that makes no framework changes before then. Moving the ledger is a kernel change, plus a later removal in the career engine when its pin reaches the kernel commit that holds it.
- **Gap meanwhile:** only the career engine's sessions keep a ledger. Elsewhere, `guardrail:intake-completeness` checks the description's list of asks, and nothing checks that the list is complete: implied legs and a session's own promises are not required entries anywhere but in the career engine. The career engine's Decisions are cited here by repository and path, which lint does not resolve, until `backlog:cross-repository-citations` gives a reference a record in another repository can carry.

## Intended Shape

A kernel Decision, with its rule in `guideline:session-conduct`, says every session keeps the requested-work ledger. It breaks a request into asks, with implied legs and its own promises as entries. It fulfils each entry, and defers one only with agreement and a backlog item. A direction to record an idea counts as that agreement, and an entry the merge completes is deferred to the merge. It reports each entry's fulfilment in the pull request description. `guardrail:intake-completeness` checks the ledger's entries. The steward's separation of a request into asks writes the same entries, so the engine session working an ask starts from them rather than breaking the request down again. The career engine then cites the kernel's rule in place of its own Decisions, which it retires when its pin reaches the kernel commit that holds the rule.
