---
decision_uuid: 3e878ef1-712c-4782-b683-981eaaf6279c
decision_slug: 2026-12-29-every-document-of-an-indexed-kind-is-listed
title: "Every document of an indexed kind is listed: its index is created where missing, and a standard module's documents sit in a section of their own"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-29
concerns: [repository-structure]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
---

# Every document of an indexed kind is listed: its index is created where missing, and a standard module's documents sit in a section of their own


## Challenge Statement

An index registry is how a reader browses a kind's documents, and the document tools keep it in step by adding a row as they create each document. Until now a row was added only where the index already existed: a principle, a checklist, a fact, a member or a grant was written with no row when its repository kept no index of the kind, and nothing reported it. A document made inside a standard module was listed in the module's section of the repository's index, but the section layout was written down nowhere, so a reader or another tool could not tell how to read or extend it, and lint read the configured index as holding only the documents under its own directory, so a module's rows there were reported as listing documents that do not exist. A document of the repository's own was also added after the index's last table, which in an index with module sections is the last module's table. Twelve principles in the standards repository sit in a module with no index anywhere today.

## Decision

1. **No document of an indexed kind is left unlisted.** A kind is indexed when its declaration says `indexed: true`; its index is `registry.md` in the first directory of the home its documents are created at, at the repository's root or the root of the standard module that keeps one. The kernel's indexed kinds are the Decision, the vocabulary registry, the guardrail, the guideline, the pattern, the checklist, the fact, the principle, the tension, the member and the grant. A kind that is not indexed is never listed.
2. **`engine-document new` creates a missing index** with the document's row, from the scaffold's template for that index where there is one, else from the kernel's index template; a row that cannot be placed still refuses the document.
3. **Lint reports a document of an indexed kind that no index lists** (`DOCUMENT_INDEXED`); an index held at the repository's root stays with `REGISTRY_SYNC`, which reads a module's section of it as listing that module's documents. The indexes are derived from the kinds' declarations alone: the lint configuration names none, so `index_registries` leaves `.engine-lint.yaml`, and a migration step removes it.
4. **A standard module's documents are listed in its section of the repository's index**, unless the module keeps its own index there: the repository's own documents in the table that opens the index, then one section per module, headed ``## In the `{slug}` Module``, with a line naming the directory of the module's documents and a table with the first table's header. A module that is its own repository keeps its own index. The layout is stated in full in `artifact-types/registry.md` § Registry, and what every kind meets in `guideline:document-kind-standard` § What Every Kind Meets, rule 6.

## Rationale

A silent gap is the failure the rule against dropping an index row guards against, and a document written where its index does not exist is that gap by another route: the reader browsing the index never learns of the document. Reading the rule consistently means the index is created rather than the row skipped, and that lint names any document that still escapes, for instance one written by hand or before this rule. Declaring which kinds are indexed keeps that one fact in the kind's declaration, where engines and standard modules declare it for their own kinds too, instead of letting the presence of a file decide; a Change, an Assumption or a backlog item has no index and gets none. The section layout is the one the standards repository already uses for its Decisions, so writing it down makes an existing practice a rule the tools and lint share, and a module's documents stay next to the repository's own in one place a reader opens.

**When to revisit:** if a kind is found whose documents a reader browses by another route than an index, or one whose index cannot sit where its declaration places it.

## Options Considered

### Create the missing index, and declare which kinds are indexed (chosen)

`engine-document new` creates the index of an indexed kind where it is missing; lint reports what no index lists.

**Advantages**

- No document of an indexed kind is written unlisted, whatever the repository held before.
- Which kinds are indexed is stated once, in the declaration, and holds alike for the kernel's kinds and every engine's and standard module's.
- Documents written by hand or before the rule are found by lint rather than by a reader who misses them.

**Disadvantages**

- A repository whose documents of an indexed kind have no index, such as a workspace's facts or the standards repository's principles, must add the index and its rows when it moves its kernel pin.
- An engine's own kind that relied on the row being added where its index happened to exist must now declare `indexed: true`.

### Keep listing only where the index exists, and warn when it does not

The document is still written unlisted, with a warning.

**Advantages**

- Nothing changes for repositories without the index.

**Disadvantages**

- The document is still left unlisted, and a warning seen once at creation is soon lost.

### Refuse the document until the index exists

**Advantages**

- Nothing is ever written unlisted.

**Disadvantages**

- It adds a step the tool can take itself, and refuses work for want of a file the tool knows how to write.

## Consequences

- Every new document of an indexed kind is listed, its index created when it is the first.
- Lint reports the documents each repository already has with no index; each repository adds them at its pin move.
- Engines and standard modules that declare kinds with an index add `indexed: true` to keep them listed.
- `index_registries` was a second list of the declarations' fact and goes: `engine-migrate` removes it from each repository's lint configuration at its pin move, and an index at the root that it never named is checked from then on.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
