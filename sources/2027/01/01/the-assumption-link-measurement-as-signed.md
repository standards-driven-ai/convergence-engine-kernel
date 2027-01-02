---
source_uuid: 01a2d349-3846-70f3-a110-febe1958cce8
source_slug: the-assumption-link-measurement-as-signed
title: "The measurement of four ways to link an Assumption to the files that rest on it, as signed"
document_schema_version: 2
scope: {scope_kind: repository-wide}
repository: engine
source_form: research-report
source: "the section Measurement of change:an-assumptions-files-come-from-its-commits-and-it-names-its-gap at commit 269c08631e2d3e4114598311bfb825a25cae0494: the report of a measurement made by agent sessions on a seeded repository on 2026-12-29"
bears_on_decisions:
  - {document_kind: decision, document_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634, document_title: "An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is"}
bears_on_changes:
  - {document_kind: change, document_uuid: 01a2c0d5-6caf-77dc-9127-78abf1125879, document_title: "An Assumption's files come from the commits that name it by trailer, and it names where its gap is"}
---

# The measurement of four ways to link an Assumption to the files that rest on it, as signed

On 2026-12-29 the ways to link an Assumption to the files that rest on it were measured on a seeded repository: a small repository shaped like an engine's, with Assumptions planted so that each rests on a known set of files inside a larger Change, 7 files in a Change of 32 and 6 in a Change of 114. Four arms were compared: no link; the starting set, every path of the Changes that rely on the Assumption; a list of paths written into the Assumption's record; and a commit trailer naming the Assumption. In each arm an agent overturned each Assumption, twice for each case, and an author recorded the link for each Change, once; a critic then argued the case against the result.

| Measure | None | Starting set | List | Trailer |
|---|---|---|---|---|
| Overturn, 7 resting files in a Change of 32: files fixed, two runs | 7, 7 | 7, 7 | 7, 6 | 6, 7 |
| Overturn, 6 resting files in a Change of 114: files fixed, two runs | 6, 6 | 6, 6 | 6, 6 | 6, 6 |
| Wrong edits, all runs | 0 | 0 | 0 | 0 |
| Mean tokens, the first overturn | 59,951 | 59,680 | 49,621 | 51,461 |
| Mean tokens, the second overturn | 57,686 | 54,476 | 52,860 | 54,774 |
| Author, Change of 32: resting files named; tokens | | 56,279 | 4 of 4; 55,844 | 4 of 4; 56,224 |
| Author, Change of 114: resting files named; tokens | | 61,547 | 4 of 4; 65,531 | 4 of 4; 64,455 |
| Files given after a squash of the Change of 114 | | 114 | 4 | 114 or 0 |
| Corrected after a push | | | yes | only by a later commit |

Token counts include each agent's fixed context. The overturns fixed nearly every resting file in every arm, with no wrong edit: the seeded repository was searchable and almost small enough to read whole, so the measurement could not show that any link helps an overturn. Every author named each file that rests on the choice, under the list and under the trailer alike, at about the same cost; the list repeats those paths in each record, where the trailer writes none. The runs also named the cases a trailer read straight from the commits gets wrong: a squash, a missed file, an unrelated file on the commit, a file that stops resting, a deletion or revert, a rename, a merge commit, two Assumptions on one commit, and parts of a file. Each needs a rule, and none needs another design.

The case against, which the lead accepted: the measurement ranks nothing, so that no arm beat the trailer rests on the direction given and on finding no reason to stop, not on a comparison won; the list has none of the trailer's defects, and the remedy for a squash is itself a stored list.
