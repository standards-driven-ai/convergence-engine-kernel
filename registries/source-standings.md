---
registry_uuid: 602611bc-1d4d-4350-8c68-54c3dad18604
registry_slug: source-standings
title: "Source Standings"
document_schema_version: 2
standing: active
---

# Source Standings

How far a source may be relied on: computed from the later records that end it, never stored, and read by `engine-context-retrieval`, which leaves a source that is not current out of its usual answers (`decision:2027-01-02-a-sources-standing-is-computed-from-later-records-and-a-source-not-current-fades`).

| Value | Meaning |
| --- | --- |
| `current` | Nothing in force has ended it: no later source supersedes it and no record in force retires it. A source needs no mark, so it counts once it reaches the default branch. |
| `superseded` | A later source, a newer reading of the same thing, names it in `supersedes`. |
| `discarded` | A record in force names it in `retires`: it is no longer to be relied on, and nothing reads it in its place. |
