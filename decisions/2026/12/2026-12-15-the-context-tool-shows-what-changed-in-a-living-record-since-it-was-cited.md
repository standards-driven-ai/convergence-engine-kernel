---
decision_uuid: 432ca2fd-9c13-410b-82f8-374385b0f3a2
decision_slug: 2026-12-15-the-context-tool-shows-what-changed-in-a-living-record-since-it-was-cited
title: "The context tool shows what changed in a living record since it was cited"
record_schema_version: 2
scope: repository
decided_on: 2026-12-15
concerns: [sourcing, change-control]
decision_form: weighed
extends:
  - {record_kind: decision, record_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d, record_title: "The context tool answers questions about a record whole, and the review battery uses it"}
  - {record_kind: decision, record_uuid: f0316a5d-1714-4799-96db-491c2562ff5b, record_title: "The kernel keeps a local version index, and every clone turns on git's changed-path filters"}
---

# The context tool shows what changed in a living record since it was cited

## Challenge Statement

A living record (a kind whose `shape` is `living` in `record-kinds.yaml`: a guideline, a registry, a pattern, a backlog item) is edited in place, so the text a citation of it was read at and the text that stands now can differ. A citation names a version (`guideline:versioning` § Citations), and `engine-versions stale` says whether an altering Change has reached the default branch since, but nothing showed what the cited text said, what it says now, or which Changes came between. A session or reviewer following a relationship to a living record had to find the commit, run `git show` and `git diff` by hand, and read each Change record to tell an altering Change from a correcting one; most did not, and worked from the current text as if it were the cited one. The form a citation names its version in is itself still open, awaiting the maintainer's ruling: today it is a read point, a merged commit (`read_at_commit`) or the Change of the same request (`read_after_change_uuid`).

## Decision

When the context tool follows a relationship to a living record, it shows the record's text at the version the citation names, its current text, a unified diff between the two, and the Changes that reached the default branch between them, each with its UUID, title, the commit where it reached the branch, and its effect marked **altering** or **correcting** (`guideline:finding-context` § Following a Citation to a Living Record).

- **The command is `since-cited <record> [--field F]`**, over the reference objects in the record's front matter; `trace --follow` names it when it reaches a living record.
- **One function reads the cited version**: `versions.queries.cited_commit`, citation in, a merged commit or a typed "no version cited", "pending" or "not resolvable" out. The stale check uses it too, so when that ruling settles the citation's form, that function alone changes.
- **It never invents an answer.** No version cited, a pending Change, or a version off the default branch's first-parent line is said, with the current text alone. A shallow clone fails closed, naming `git fetch --unshallow`.
- **A sealed record gets no view**: its text never changes, so every citation of it reads the same text.
- **"Current text" is this checkout's file**, so an edit not yet merged shows in the diff with no Change listed; the maintainer agreed ("That seems appropriate").
- **`gather --since-cited` gives both in one call.** The maintainer asked for it now: "Ideally, one agent turn would allow the tooling to get both the content it's needs along with relevant past versions if it requests that." The flag adds the since-cited view of the subject's citations to the bundle; it is off by default, to save tokens.
- **What the view holds is described in `since-cited --help`**, and `guideline:finding-context` says only when to use it, so the description has one home beside the code that produces it. The maintainer asked for this form here, and will weigh it for other commands separately.
- **Git work stays bulk and bounded**: the version index lists the Changes; one `git cat-file --batch` reads every cited text and Change record.

## Rationale

The ruling makes the difference between the cited text and the current one something the tool shows rather than something each reader must reconstruct: a reader judges whether a later Change matters to the work that cited the record by reading it, and the altering or correcting mark says at a glance whether the intent moved. Everything it needs already existed. The version index places each Change on the default branch's first-parent line and records its effect on each record it covers; git holds every past text. So the view is a composition of what the kernel keeps, with no new store.

Putting the reading of a citation's version behind one function is what lets the work go ahead before the citation's form is settled: the read point is the only form the kernel has today, and every consumer asks the function rather than reading the fields, so a new form changes one function and its parser.

A dedicated command fits the context tool better than widening an existing one. `trace` answers with a set of files, one line each; adding two texts and a diff per member would bury the set. `show` and `read` take one file and know nothing of who cited it at which version. The citation lives in the citing record, so the command takes the citing record as its subject.

**When to revisit:** when the citation's version form is ruled (change `cited_commit` alone); when citations into another repository or a workspace need the same view (today they are left to their holder); or when readers ask for the view inside `gather` recipes.

## Options Considered

### A dedicated command, `since-cited`, with a pointer from `trace --follow` (chosen)

`since-cited <record> [--field F]` gives, for each reference object in the record's front matter, the versioned view of each living record cited; `trace --follow` says when it reached a living record and names the command.

**Advantages**

- The citation, which holds the version, is read from the record that holds it, so the view is exact for each citation rather than for the target alone.
- `trace` keeps its contract of one line per file; the long texts appear only when asked for.
- A record citing only sealed records never needs history, so the command still answers in a shallow clone for them.

**Disadvantages**

- One more command to learn; a reader following a chain with `trace` must run a second command to see the texts.

### Widen `trace --follow` to print the versioned view for each living record reached

**Advantages**

- One command answers the whole question while following a chain.

**Disadvantages**

- The answer stops being a set of files with reasons: two texts and a diff per member make a long chain unreadable, and the long-answer handling written for sets would cut it.
- Past depth 1 the citation that holds the version is not the subject's, so the view would mix versions named by different records.

### Widen `show` or `read` with the versioned view

**Advantages**

- `read` already prints text.

**Disadvantages**

- Both take the target, which carries no version; the version lives in each citation, so they would need the citing record as a second argument anyway.

## Consequences

Readers and reviewers see what changed in a living record since it was cited, and whether the intent moved, from one call. The stale check and the new view read a citation's version through one function, which is where the ruling on the citation's form will land. Citations into another repository or a workspace get no view yet; the answer says so.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
