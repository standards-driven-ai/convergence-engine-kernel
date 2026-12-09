---
decision_uuid: b77250e1-c145-459d-893b-31612bd6e675
decision_slug: 2026-12-09-request-log-files-are-named-by-their-own-uuid-so-merges-never-conflict
title: "Each request-log and queue file is named by a UUID minted for it and written once, so merges never conflict"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [repository-structure, change-control]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T12:32:19Z"}
related_records:
  - {record_kind: guideline, record_uuid: 59c08b9a-2dde-4691-9640-8fae2ef86ca3, record_title: "Messages between an engine and its steward"}
  - {record_kind: pattern, record_uuid: 28b8b2b9-d84a-46d8-aede-f95f209c878e, record_title: "An Engine's Message to Its Steward"}
---

# Each request-log and queue file is named by a UUID minted for it and written once, so merges never conflict

## Challenge Statement

The steward keeps a request's log, with its message queue, in the group workspace, and two hosts may each work on the group's requests, committing to their own side branch and merging into the workspace's default branch. The kernel's queue named each message by the stream's next sequence number (`{sequence}-{message_uuid}.md`), counted under a lock that holds only on one machine, and each acknowledgement by its message alone (`{message_uuid}.yaml`). Two hosts writing the same stream could each write sequence 3, or each acknowledge the same message, and the merge then conflicted on a file the steward and the engines read but never edit. A conflict in the request log stops the merge that carries the other host's work until a person resolves a file no person writes.

## Decision

- **Request-log and queue files never cause a merge conflict.**
- **Each file is named by a UUID minted for it and written once.** The UUID is time-ordered, so files still sort by when they were written; no file is ever written at a path another write could also choose.
- **A queue's messages are ordered by their UUIDs, not by a count.** A message is `messages/{message_uuid}.md`; an acknowledgement is `acknowledgements/{message_uuid}-{acknowledgement_uuid}.yaml`. The transport returns the path it wrote.

The queue's layout in full: `guideline:engine-messages` § Where Messages Are Kept; the message header: `pattern:engine-message` § The Header. The steward's other request-log files are the steward's to name under the same rule.

## Rationale

A name that only one write can choose is the one property that makes concurrent writers on separate branches merge cleanly, whatever order the merges happen in; a counter shared across machines cannot give it without a coordinator the request log does not have. A time-ordered UUID keeps the order a reader needs from the name itself, so dropping the count costs nothing for ordering.

**When to revisit:** when a reader must know that a message has not yet arrived (`backlog:queue-detects-a-message-still-to-arrive`), or when a transport other than files committed to git carries the queue.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- **Gap detection is lost.** Nothing counts a stream any more, so a receiver can no longer tell that a message has not arrived: a message that arrives by a later merge with an earlier UUID is listed in its place among the unread, and nothing waits for it. Restoring it is `backlog:queue-detects-a-message-still-to-arrive`.
- The `sequence` header field, the inbox's gap report and the count in `engine-signal send`'s output go. `append_message` and `add_acknowledgement` return the path they wrote, so a caller that commits it no longer rebuilds the layout; the steward moves to them when its kernel pin moves.
- A message acknowledged on two hosts keeps both acknowledgements and counts as acknowledged once; on one machine a second is still refused.
- A file named in the earlier layout is refused, not skipped. No queue in that layout was kept, so no migration exists.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
