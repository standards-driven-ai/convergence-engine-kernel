---
decision_uuid: 432ca2fd-9c13-410b-82f8-374385b0f3a2
decision_slug: 2026-12-15-the-context-tool-shows-what-changed-in-a-living-document-since-it-was-cited
title: "The context tool shows what changed in a living document since it was cited"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-15
concerns: [sourcing, change-control]
decision_form: weighed
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {document_kind: decision, document_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d, document_title: "The context tool answers questions about a document whole, and the review battery uses it"}
  - {document_kind: decision, document_uuid: f0316a5d-1714-4799-96db-491c2562ff5b, document_title: "The kernel keeps a local version index, and every clone turns on git's changed-path filters"}
---

# The context tool shows what changed in a living document since it was cited

## Challenge Statement

A living document (a kind whose `shape` is `living` in `document-kinds.yaml`: a guideline, a registry, a pattern, a backlog item) is edited in place, so the text a citation of it was read at and the text that stands now can differ. A citation names a version (`guideline:versioning` § Citations), and `engine-versions stale` says whether an altering Change has reached the default branch since, but nothing showed what the cited text said, what it says now, or which Changes came between. A session or reviewer following a relationship to a living document had to find the commit, run `git show` and `git diff` by hand, and read each Change record to tell an altering Change from a correcting one; most did not, and worked from the current text as if it were the cited one. A citation names its version as `v{n}`, or `v{base}+{tag}` while the Change that makes it is unmerged, or by the merged commit it was read at (`decision:2026-12-16-a-citation-names-a-merged-version-by-number-and-a-pending-one-by-its-change`).

## Decision

When the context tool follows a relationship to a living document, it shows a unified diff from the document's text at the version the citation names to its current text, and the Changes that reached the default branch between them, each with its UUID, title, the commit where it reached the branch, and its effect marked **altering** or **correcting** (`guideline:finding-context` § Following a Citation to a Living Document).

- **Diffs by default.** When the session already holds the current text unchanged (`--known <session>`), the view gives the diffs and the Changes alone; otherwise it gives the current text whole, once per document in the answer, with the diffs. The cited text is never repeated whole, since the diff and the current text hold it; `read <record>@<version>` gives it whole when the work needs it.

- **The command is `since-cited <record> [--field F]`**, over the reference objects in the document's front matter; `trace --follow` names it when it reaches a living document.
- **One function reads the cited version**: `versions.queries.cited_commit`, citation in, a merged commit or a typed "no version cited", "pending" or "not resolvable" out. The stale check uses it too, so a change to the citation's form changes that function alone.
- **It never invents an answer.** No version cited, a pending Change, or a version off the default branch's first-parent line is said, with the current text alone. A shallow clone fails closed, naming `git fetch --unshallow`.
- **A sealed record gets no view**: its text never changes, so every citation of it reads the same text.
- **A living document cited by a plain ID, in the body or as a string in a front-matter field, is listed once as "no version cited"**, without its text: a plain ID names no version, and listing it tells the reader the citation exists and can be followed or given a version.
- **A document of the pinned kernel is read in the kernel's history** when `--kernel-clone` names a local clone of the kernel holding the pinned commit (the commit the installer recorded). Its Changes are those up to the pinned commit, and its current text is the pinned copy the installed kernel carries. Without a clone the view says the pinned kernel holds it and how to give one.
- **"Current text" is this checkout's file**, so an edit not yet merged shows in the diff with no Change listed.
- **`gather --since-cited` gives both in one call.** One agent turn gets both the content it needs and the past versions it asks for. The flag adds the since-cited view of the subject's citations to the bundle; it is off by default, to save tokens.
- **What the view holds is described in `since-cited --help`**, and `guideline:finding-context` says only when to use it, so the description has one home beside the code that produces it. Other commands are weighed for the same form separately.
- **A current text the bundle already gave is not repeated** in `gather --since-cited`.
- **Git work stays bulk and bounded**: the version index lists the Changes; one `git cat-file --batch` reads every cited text and Change record.

## Rationale

The ruling makes the difference between the cited text and the current one something the tool shows rather than something each reader must reconstruct: a reader judges whether a later Change matters to the work that cited the document by reading it, and the altering or correcting mark says at a glance whether the intent moved. Everything it needs already existed. The version index places each Change on the default branch's first-parent line and records its effect on each document it covers; git holds every past text. So the view is a composition of what the kernel keeps, with no new store.

Putting the reading of a citation's version behind one function let the work go ahead before the citation's form was settled: every consumer asks the function rather than reading the fields, so the ruled form changed one function and its parser.

A plain ID in prose names no version, so the view cannot compare texts for it, but leaving it out silently would hide a citation from a reader checking what a document relies on; one line per document, without its text, keeps the answer short. An engine's citations of the kernel's documents are among the commonest it makes, and the installed kernel carries no history, so a local clone of the kernel is the one place that history can come from; the pinned commit bounds it, so the Changes shown are the ones the engine actually runs with.

The diff is what a reader of the view needs to judge a later Change; the cited text whole repeats the current text wherever the document changed little, which is the common case, and a session that has already read the current text in an earlier call pays for it again. Giving the diffs by default, the current text once when the session lacks it, and the cited text on request through `read <record>@<version>` costs what changed, as the rest of the tool's version answers do (`decision:2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once`). On the kernel, a since-cited answer for one Decision citing two living guidelines took 32,599 characters the first time a session asked and 2,478 when it asked again with `--known` (measured 2026-12-28).

A dedicated command fits the context tool better than widening an existing one. `trace` answers with a set of files, one line each; adding two texts and a diff per member would bury the set. `show` and `read` take one file and know nothing of who cited it at which version. The citation lives in the citing document, so the command takes the citing document as its subject.

**When to revisit:** when the citation's version form changes (change `cited_commit` alone); when citations into another repository or a workspace, other than the pinned kernel, need the same view (today they are left to their holder); or when the kernel clone's path becomes a setting (unified settings).

## Options Considered

### A dedicated command, `since-cited`, with a pointer from `trace --follow` (chosen)

`since-cited <record> [--field F]` gives, for each reference object in the document's front matter, the versioned view of each living document cited; `trace --follow` says when it reached a living document and names the command.

**Advantages**

- The citation, which holds the version, is read from the document that holds it, so the view is exact for each citation rather than for the target alone.
- `trace` keeps its contract of one line per file; the long texts appear only when asked for.
- A document citing only sealed records never needs history, so the command still answers in a shallow clone for them.

**Disadvantages**

- One more command to learn; a reader following a chain with `trace` must run a second command to see the texts.

### Diffs by default, the current text whole only when the session lacks it (chosen)

**Advantages**

- An answer costs what changed; a session that holds the current text is not given it again.

**Disadvantages**

- A reader who wants the cited text whole asks for it with a second command.

### The cited text, the current text and their diff, every time

As this Decision first ruled.

**Advantages**

- Every text is in the one answer, with nothing to ask for again.

**Disadvantages**

- Two whole texts per citation, however little changed, and the current text again in every call that cites the document.

### Widen `trace --follow` to print the versioned view for each living document reached

**Advantages**

- One command answers the whole question while following a chain.

**Disadvantages**

- The answer stops being a set of files with reasons: two texts and a diff per member make a long chain unreadable, and the long-answer handling written for sets would cut it.
- Past depth 1 the citation that holds the version is not the subject's, so the view would mix versions named by different documents.

### Widen `show` or `read` with the versioned view

**Advantages**

- `read` already prints text.

**Disadvantages**

- Both take the target, which carries no version; the version lives in each citation, so they would need the citing document as a second argument anyway.

## Consequences

Readers and reviewers see what changed in a living document since it was cited, and whether the intent moved, from one call. A session that names itself with `--known` pays for each current text once; a caller that used the cited text whole from the view asks `read <record>@<version>` instead. The stale check and the new view read a citation's version through one function, which is where the ruling on the citation's form will land. Citations into another repository or a workspace get no view yet; the answer says so.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
