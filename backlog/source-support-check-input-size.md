---
backlog_item_uuid: a787c272-27e0-450a-bbc3-c0976bbc610e
backlog_item_slug: source-support-check-input-size
title: "The source-support closed-question check sends a reported 2.5 MB of input"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-15
discovered_by: "An engine session running the use-case module's checks, reported through the steward"
trigger: "The next run of the use-case module's source-support check on a real workspace, or when closed-question costs are first measured per check"
concerns: [efficiency, guardrails]
related_records:
  - {record_kind: decision, record_uuid: ee03fa61-edb6-42b4-a58b-9a7e2d198f2f, record_title: "Hybrid guardrails ask closed questions, behind two gates on what may be sent"}
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
---

# The source-support closed-question check sends a reported 2.5 MB of input

## What

The use-case standard module's source-support check (`USE_CASE_SOURCE_SUPPORTS`, `standard-modules/result-kind/use-case/checks/` in `convergence-engine-standards` at commit a859ace424392fd0897f892cd8052146a0cde5da) asks one closed question per statement, and each question's state is the statement with the full stored text of every source it cites. Statements citing the same large source repeat it whole in every question, so a run's input was reported at about 2.5 MB (the steward's request 01a27cc1-6a21-72aa-b14b-cdf3a0253245; secondhand, TODO(verify)). The kernel's side: requests are grouped by a shared state (`guideline:review-battery` § Battery Modes, Hybrid), and no two statements share one, so nothing is shared; the kernel sets no ceiling on an item's size.

## Why It Matters

The known gap meanwhile: the check is expensive per run, in tokens and in money where the service is used, and slow where the questions fall to a review agent; a large source can also exceed a model's input, turning items into failed requests owed to an agent.

## Context to Resume

- A session observation: an engine session reported, in the steward's request 01a27cc1-6a21-72aa-b14b-cdf3a0253245, about 2.5 MB of input; the figure is the reporter's, not measured here (TODO(verify)), and should be re-measured before and after.
- The planner: `plan_source_supports` in the use-case module's `utils/closed_questions/source_supports.py` (`convergence-engine-standards` at commit a859ace424392fd0897f892cd8052146a0cde5da); the kernel's batching: `maximum_questions_per_request` and shared-state grouping (`guideline:review-battery` § Battery Modes).
- Options to weigh: (a) the kernel lets a question carry a shared context (the source) apart from its per-item state, so questions about one source share one request with the source sent once; (b) the module sends only the passages of a source near the statement (retrieval), at the risk of missing the supporting passage; (c) a per-item size ceiling in the kernel, above which an item goes to the agent. (a) is the kernel's work; (b) is the standards repository's, and the two combine.
- Which engine session made the report was not recorded with the request; ask the steward, which holds request 01a27cc1-6a21-72aa-b14b-cdf3a0253245, before designing.
- The fix may belong partly in `convergence-engine-standards`; route each part to its owner (`guideline:repository-routing`).

## Intended Shape

The source-support check's input for a fixture with several statements citing one large source is measured, and falls by roughly the factor of statements per source: the source is sent once per request, not once per statement. A ceiling on an item's size sends an oversize item to the review agent rather than failing the request. Both are tested with a fixture source of known size.
