---
registry_uuid: 1ffb8b3b-ce20-415f-a8eb-3a0b0f2fcab1
registry_slug: standings
title: "Standings"
document_schema_version: 2
standing: active
---

# Standings

Where a living document (one edited in place, such as a registry) stands. Stored in its `standing` field, which holds `active`, `superseded` or `retired`: a living standard stored `active` is `draft`, computed and never stored, while none of the Decisions that back it is ratified (`decision:2026-12-16-a-living-standard-takes-its-standing-from-the-decisions-that-back-it`; `STORED_STANDING`). A Decision is sealed and stores no standing; its standing is computed from later records. Why the values are these: `decision:2026-11-26-status-fields-are-named-per-vocabulary`; `expired` is derived and never stored, so it is not listed.

| Value | Meaning |
| --- | --- |
| `draft` | Not in force yet: computed, never stored on a living document |
| `active` | In force |
| `superseded` | Taken over by a later document |
| `retired` | Set aside; nothing took over |
