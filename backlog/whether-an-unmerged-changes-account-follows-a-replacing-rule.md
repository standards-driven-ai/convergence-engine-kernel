---
backlog_item_uuid: c11758f0-f0fb-4a53-aac0-54d1b886275d
backlog_item_slug: whether-an-unmerged-changes-account-follows-a-replacing-rule
title: "Whether an unmerged Change's account is rewritten to a replacing rule or keeps the account of its day"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2027-01-02
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "Before the next request whose branch outlives a rule its Changes describe, or when a review finds a Change's account and its pull request description giving different reasons"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 53f7032c-2b5a-4956-a611-c68d4cdecaf7, document_title: "One commit belongs to one Change, trailers go on commits, and only a merge that resolves conflicts carries them"}
  - {document_kind: decision, document_uuid: 89e87d36-d5e1-4329-bd53-6c181a8708fb, document_title: "Every governed file is a document, and a record is an account written at the time"}
  - {document_kind: decision, document_uuid: 511680cb-1795-4e54-8462-2367c7ec75d7, document_title: "Merge commits count toward no Change"}
  - {document_kind: decision, document_uuid: feeea0eb-b9fd-403a-b1a7-548b7d4ba42e, document_title: "A correction keeps a Change's signature, and the signature names the correcting commit"}
---

# Whether an unmerged Change's account is rewritten to a replacing rule or keeps the account of its day

## What

No standard says whether the account in a Change record that has not merged is rewritten when a later rule replaces the one its work was done under, or keeps the account of the day its work was done. The same holds for a statement of state in the account, such as a Decision's text awaiting approval, once that state changes. `decision:2026-12-31-every-governed-file-is-a-document-and-a-record-is-an-account-written-at-the-time` point 1 makes a record an account written at the time, and its point 7 keeps a Change's text through a rename of a term; both lean toward the account of its day, but point 7 speaks of renames only. Point 3 of `decision:2027-01-02-a-correction-keeps-a-changes-signature-and-the-signature-names-the-correcting-commit` clears a Change's signature when an edit changes what was done or why, so rewriting an account to a new rule costs a new signature.

## Why It Matters

A request that runs long enough to see a rule replaced leaves its Change records describing work in the terms of either rule. Left open, one session rewrites an account and another keeps it, and a Change record and its pull request description can give different reasons for the same commit.

## Context to Resume

Found by the review battery's sixth run on the Change requests of 2027-01-02 (`guard-log/2027-01-02-0342-r10-reorder-01a2d47f-5891-7477-9663-34a6f6182040.yaml`, guardrail decision-retrospective). `change:main-merges-into-change-support` was rewritten, on the maintainer's ruling, to say its merge counts toward no Change (`decision:2027-01-01-merge-commits-count-toward-no-change`), though its merge was made, and carries trailers, under the earlier rule that a merge resolving conflicts carries the trailer of each Change whose conflicts it resolves (`decision:2026-12-15-one-commit-belongs-to-one-change-and-only-a-resolving-merge-carries-trailers`). Three signed Changes of 2027-01-02 still say their Decision's text awaits the maintainer's approval, though each Decision is now ratified, while the source-sealing Change, whose account was rewritten, drops that sentence from its Rationale but still calls its Decision unratified.

**Gap meanwhile:** each case is put to the maintainer, as this one was.

## Intended Shape

A Decision, and a line in `guideline:changes-and-commits` or `guideline:members-and-grants` § Ratifying a Record, saying which an unmerged Change's account follows, and, if it keeps the account of its day, how it notes the rule that replaced the one it describes.
