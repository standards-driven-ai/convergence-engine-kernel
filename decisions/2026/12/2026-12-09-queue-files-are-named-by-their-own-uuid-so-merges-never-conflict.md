---
decision_uuid: b77250e1-c145-459d-893b-31612bd6e675
decision_slug: 2026-12-09-queue-files-are-named-by-their-own-uuid-so-merges-never-conflict
title: "Each message-queue file is named by a UUID minted for it and written once, so merges never conflict"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-09
concerns: [repository-structure, change-control]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T15:30:15Z"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 59c08b9a-2dde-4691-9640-8fae2ef86ca3, document_title: "Messages between an engine and its steward"}
cites_patterns:
  - {document_kind: pattern, document_uuid: 28b8b2b9-d84a-46d8-aede-f95f209c878e, document_title: "An Engine's Message to Its Steward"}
---

# Each message-queue file is named by a UUID minted for it and written once, so merges never conflict

## Challenge Statement

The kernel's message queue (`convergence_engine_kernel.messages.transport`) can be kept in a git repository that two hosts each write, committing to their own branch and merging into its default branch. A merge conflict there costs a resolution step on files no one should need to reconcile, and risks a message being lost or duplicated in the resolution. The queue named each message by the stream's next sequence number (`{sequence}-{message_uuid}.md`), counted under a lock that holds only on one machine, and each acknowledgement by its message alone (`{message_uuid}.yaml`). Two hosts writing the same stream could each write sequence 3, or each acknowledge the same message, and the merge would then conflict.

## Decision

- **Message-queue files never cause a merge conflict.**
- **Each file is named by a UUID minted for it and written once.** The UUID is time-ordered, so files still sort by when they were written; no file is ever written at a path another write could also choose.
- **A queue's messages are ordered by their UUIDs, not by a count.** The transport returns the path it wrote.

The layout: `pattern:engine-message` § Where It Is Kept; how a session reads and acknowledges: `guideline:engine-messages` § Where Messages Are Kept. Other files an engine commits where two hosts merge are that engine's to rule on, in its own repository.

## Rationale

A name that only one write can choose is the one property that makes concurrent writers on separate branches merge cleanly, whatever order the merges happen in; a counter shared across machines cannot give it without a coordinator the queue does not have. A time-ordered UUID keeps the order a reader needs from the name itself, so dropping the count costs nothing for ordering.

**When to revisit:** when a reader must know that a message has not yet arrived (`backlog:queue-detects-a-message-still-to-arrive`), or when a transport other than files committed to git carries the queue.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- **Gap detection is lost.** Nothing counts a stream any more, so a receiver can no longer tell that a message has not arrived: a message that arrives by a later merge with an earlier UUID is listed in its place among the unread, and nothing waits for it. Restoring it is `backlog:queue-detects-a-message-still-to-arrive`.
- The `sequence` header field, the inbox's gap report and the count in `engine-signal send`'s output go. `append_message` and `add_acknowledgement` return the path they wrote, so a caller that commits it no longer rebuilds the layout; a caller that commits what it wrote moves to them when its kernel pin moves.
- A message acknowledged on two hosts keeps both acknowledgements and counts as acknowledged once; on one machine a second is still refused.
- A file named in the earlier layout is refused, not skipped. No migration exists: no queue in that layout was found (searched 2026-12-09 on the machine this was made on: its group workspace, and the directory holding the kernel, the engines and the standards repository, held no `message-queue` directory and no `.engine-signal/outbox`).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
