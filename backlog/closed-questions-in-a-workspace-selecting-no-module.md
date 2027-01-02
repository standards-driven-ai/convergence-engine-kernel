---
backlog_item_uuid: f3915348-fb32-4b68-8614-846457702307
backlog_item_slug: closed-questions-in-a-workspace-selecting-no-module
title: "engine-review closed-questions runs in a workspace that selects no standard module"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-15
discovered_by: "An engine session running a module's checks in a workspace, reported through the steward"
trigger: "A workspace that selects no standard module first needs a module's closed-question checks on its records, or on-request"
concerns: [guardrails, standards-packages]
related_records:
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
  - {record_kind: decision, record_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f, record_title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent"}
---

# engine-review closed-questions runs in a workspace that selects no standard module

## What

`engine-review closed-questions --provider {slug} {record …}` refuses to run in a workspace that selects no standard module: it finds providers only among the standard modules the repository selects or holds (`closed_question_provider` in `src/convergence_engine_kernel/review/module_checks.py`), and fails with "no selected or held standard module provides the closed-question guardrails {slug}". A workspace whose records are of a module's kind but which does not select that module (the group's workspace, or one that holds records written elsewhere) cannot have them checked at all.

## Why It Matters

The known gap meanwhile: such records are checked by nothing, not even the review-agent form every module check declares for groups without the service. A person has to copy them into a repository that selects the module, or select the module only to run its checks.

## Context to Resume

- Where it comes from: the refusal above, a session observation reported by an engine session in a workspace, as relayed in the steward's request 01a27cc1-6a21-72aa-b14b-cdf3a0253245 (secondhand, TODO(verify)); the refusal itself is the kernel's own code, read here.
- The rule it meets: `guideline:review-battery` § Standard Module Closed-Question Guardrails; the disclosure gates of `decision:2026-11-27-hybrid-guardrails-ask-closed-questions-behind-two-gates`, which stay fail-closed whatever is chosen here.
- Options to weigh: (a) `--module {reference}` naming a module release to load from the cache or its repository, without selecting it; (b) refuse, but name the module to select and the command that selects it; (c) select the module implicitly from the records' kinds. (c) hides a choice the group should make; (b) is the cheap first step.
- Which engine session made the report was not recorded with the request; ask the steward, which holds request 01a27cc1-6a21-72aa-b14b-cdf3a0253245, before designing.
- Open question: whether checking records against a module the repository does not select is ever right, or whether those records' presence there is itself the problem.

## Intended Shape

In a workspace that selects no standard module, `engine-review closed-questions` either runs a named module release's checks over the named records (loaded from the cache, the module's kinds read as the records' own, the disclosure gates applied as anywhere else), or refuses with the module to select and the exact command. A test covers each path, and the owed-item path still works without the service.
