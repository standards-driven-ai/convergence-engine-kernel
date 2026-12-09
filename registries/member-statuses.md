---
registry_uuid: 3f9dda84-d752-4799-a1ba-08b1ab3bce77
registry_slug: member-statuses
title: "Member Statuses"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
  - {record_kind: guideline, record_uuid: 88e96158-457b-49cf-9154-030eb3237b34, record_title: "Members, Grants and Ratification"}
---

# Member Statuses

Where a member stands, stored in a member record's `member_status` (`decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant`; what leaving does to grants: `guideline:members-and-grants`).

| Value | Meaning |
| --- | --- |
| `active` | A member of the group. Their grants hold as their own terms say |
| `left` | No longer a member, from the record's `left_on`. Every grant they hold, and every grant beneath one of theirs, holds for no mark dated on or after that day; marks made before it stand |
