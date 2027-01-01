---
fact_uuid: 5b3a75c5-eb22-45d0-8be8-6637c4dc96fe
fact_slug: the-assumption-link-measurement-ranked-no-way-of-linking
title: "A measurement of ways to link an Assumption to its files ranked none above the others"
document_schema_version: 4
scope: {scope_kind: repository-wide}
standing: active
concluded_on: 2027-01-01
cited_sources:
  - {document_kind: source, document_uuid: 01a2d349-3846-70f3-a110-febe1958cce8, document_title: "The measurement of four ways to link an Assumption to the files that rest on it, as signed"}
recheck_when: "a new measurement of the ways to link an Assumption to the files that rest on it is made"
cites_decisions:
  - {document_kind: decision, document_uuid: 42d5f997-4cb1-4a85-9312-a90b3d055634, document_title: "An Assumption's files come from the commits that name it by trailer, and the Assumption names where its gap is"}
---

# A measurement of ways to link an Assumption to its files ranked none above the others

## Fact

As measured on 2026-12-29 on a small seeded repository, four ways to link an Assumption to the files that rest on it (no link, the relying Changes' paths, a list of paths in the Assumption's record, and a commit trailer naming the Assumption) were not ranked by the result:

- **Overturns.** Every way let an agent fix nearly every resting file, with no wrong edit, so the measurement does not show that any link helps an overturn.
- **Authors.** Under the list and under the trailer alike, the author of each Change named every resting file, at about the same token cost; the list repeats those paths in each record, and the trailer writes none.
- **Where a trailer read from commits goes wrong.** A squash, a missed file, an unrelated file on the commit, a file that stops resting, a deletion or revert, a rename, a merge commit, two Assumptions on one commit, and parts of a file. Each needs a rule; none needs another design.
- **Against the trailer.** The list has none of these defects, and the remedy for a squash is itself a stored list; choosing the trailer rested on the direction given, not on a comparison it won.

## Basis

The source's table gives the files fixed and wrong edits in each overturn and the authors' counts and tokens; the paragraph after it states that the repository was small and searchable enough that no link could show a benefit, and lists the cases a trailer gets wrong; its last paragraph states the case against the trailer. The measurement covered two planted cases in one small repository, with two overturn runs and one author run each; it says nothing of large repositories, where a link may matter.
