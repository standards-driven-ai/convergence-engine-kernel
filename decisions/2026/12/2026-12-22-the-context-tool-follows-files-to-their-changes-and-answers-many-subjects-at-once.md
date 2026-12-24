---
decision_uuid: fcee6b00-3492-493a-bb92-6bc199cbabe5
decision_slug: 2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once
title: "The context tool follows files to the Changes that made them, and answers many subjects in one normalized call"
record_schema_version: 3
scope: {scope_kind: repository-wide}
decided_on: 2026-12-22
concerns: [efficiency, change-control]
decision_form: weighed
extends:
  - {record_kind: decision, record_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d, record_title: "The context tool answers questions about a record whole, and the review battery uses it"}
cites_decisions:
  - {record_kind: decision, record_uuid: 5f9f2d1b-4859-42c0-9da2-4dfdb027db2d, record_title: "A squash commit carries a trailer for each Change, and Changes store their paths only where squash merging is on"}
cites_guidelines:
  - {record_kind: guideline, record_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, record_title: "Finding Context", version: v1+720e4b}
  - {record_kind: guideline, record_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, record_title: "Changes and Commits", version: v1+957424}
---

# The context tool follows files to the Changes that made them, and answers many subjects in one normalized call

## Challenge Statement

Every commit names its one Change by a `Change-UUID` trailer (`guideline:changes-and-commits` § Which Change a Commit Belongs To), and a Change names the records it covers, the standards it conforms to, the Assumptions it relies on and the objections it resolves. The context tool read none of it: its index held the files, never the history, so it could not go from a code file to the Changes that made it, and no recipe gathered a Change with what it relates to. A session changing code had to run `git log`, read each trailer, find each Change record and follow its fields by hand, so it seldom learned which Decisions and standards the code it was changing had been made under.

The tool also took one subject a call. A question about a hundred files took a hundred calls, each running its own queries (an N+1 pattern), and their answers repeated what they shared: on the kernel's own history, a hundred files made by nine Changes gave 6,373,211 characters (about 1.6 million tokens) and 2,292 queries asked one at a time, against 130,391 characters (about 33,000 tokens) and 23 queries asked once (measured on the branch that adds this, 2026-12-22). The same holds for every command that takes a subject, not only files.

## Decision

The context tool reads commit trailers, answers questions about many subjects in one call, and gives each item once (`guideline:finding-context` § Ask the Tool by Task, § Asking About Many Subjects at Once).

- **The index holds the history.** Each commit HEAD reaches, the Changes it names (by trailer, or for a commit with none by the Change records it adds, as a squash does), the paths it changed (for a merge, the paths it resolved) and each rename, brought up to date from git with the files: only the new commits when the HEAD last read is an ancestor, all of them otherwise. Nothing is written into code files.
- **`gather artifact <path|directory|glob…>`** gives the Changes that made those files, newest first: every Change named by a commit that changed the path or a name it had before a rename (up to that rename), and every Change whose `covers_records` names it.
- **`gather change <change…>`** gives a Change's bundle: its record; each record it covers with the effect and the version that effect gave (`v{n}` once merged, the pending form while open, none for a migration); each standard in `conforms_to` at the version it names; its `relies_on_assumptions` and `resolves_objections`; its commits with the paths each changed. Patches only with `--diffs`.
- **`edit-record` and `change-impact` list the Changes that made the subject**, so bundles not aimed at Changes include them.
- **Every command that takes a subject takes many**: `governs`, `cited-by`, `reach`, `trace`, `since-cited`, `show`, `read` and `gather`. The whole subject set is resolved and answered in set-based queries, so the query count does not grow with the subjects; a test holds it.
- **Several subjects give one normalized answer**: an edges table, from each subject to each item (and from a Change to what it relates to), with the relationship and the version, grouped so edges sharing all but their source, then all but their target, are one row; and an items table holding each item exactly once. One subject answers as before.
- **Manifest first.** `gather` gives IDs, titles, standings, versions, edges and an approximate size for each item; `--text` adds the texts, and `read <item…>` gives many items' texts in one answer.
- **A session is a name its caller chooses.** `--known <session>` on `read` and `gather` lists an item whose text an earlier call naming that session delivered, unchanged, by ID only; the call log keeps each call's deliveries under the name, with a digest of each text, so a changed text is delivered again.
- **Items are kept by UUID and shown by ID.** A record's item, and what a session holds of it, is keyed by the record's UUID (with its section, where only one is meant); the answer displays its `kind:slug`. A file that is no record is keyed by its path, a commit by its hash.
- **Versions are read set-based.** Every version question the tool asks (the version each Change gave each record it covers, each citation's version for `since-cited`, each version `read` is asked for) reads the version index once for all the records asked about, in a fixed number of queries; a test holds it. `read <record>@<version>…` names a record at versions: one is given whole and each other as a unified diff from it, from the current text when the record is also named without a version (the latest), else from the version `--against` names or the newest named; `--whole-versions` gives each version whole.
- **A large migration Change is counted.** A Change whose `covers_records` holds 20 or more `migrated` entries gives them as a count, not one item each, and its item says it is a migration Change whose migrated texts need no reading; `read` on it lists them. Its other covered records are listed as any Change's.
- **A squash is split by each Change's paths.** Where squash merging is on (`squash_merge_allowed`), a commit naming several Changes gives each path only to the Changes whose stored `changed_paths` list it; elsewhere a commit's paths belong to every Change it names, as before.
- **Commits before trailers are one item.** Every commit that changed a subject and names no Change is grouped as one `before Changes` item, with an edge from each subject it changed and the hashes `read` takes; no Change is inferred for them.

## Rationale

Git history and the trailers already state which Change made each file; the tool only had to read them where it reads everything else, so the answer stays as fresh as the files and costs no new record or field. Reading the trailers into the same index as the files keeps one refresh, one cache and one place to query, and lets a file's Changes join its records in the same set-based queries.

The cost of a context call is the tokens it returns, and most of what a hundred one-subject answers return is the same few Changes and records again. A normalized answer states each relationship once as an edge and each item once, so its size grows with what is distinct rather than with the number of subjects; grouping edges keeps a hundred subjects made by one Change, or one Change covering a hundred records, to one row. Answering the set in set-based queries removes the N+1 pattern from the tool itself, which is what lets a session ask a hundred subjects at once without waiting a hundred times as long. Giving the manifest first lets a session see sizes before it pays for texts, and fetch only the texts it needs in one more call.

Keying an item by its UUID makes the same record one item, and one delivered text, whichever name or path reached it and across a rename; showing its ID keeps the answer readable. Versions follow the same rule as subjects: a set-based reader keeps the cost of a question fixed by the question, and giving one version whole with the others as diffs costs what changed, not each whole text again. A migration touches records mechanically, so listing each migrated record costs tokens and says nothing of what the Change decided: on the kernel's own history, one migration Change made 64% of the items of a hundred-file answer. The threshold of 20 lies below the two migrations measured (92 and 217 migrated records) and above what listing costs to read (about 70 tokens a row). A squash keeps no commit per Change, but where squash merging is on each Change stores its `changed_paths` (`decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on`), which tells the Changes in one squash apart. A commit made before trailers names no Change, and inventing one from dates would state what no record states; grouping them as one item keeps them visible at the cost of one row.

A session cannot be read from the call: the tool sees no conversation, and several sessions may share one repository's log. Reading one from a harness would tie the kernel to that harness's identity, against vendor independence. So the caller names it, and the tool keeps the deliveries under that name; a digest of each text means a session is never told it holds a text that has since changed.

**When to revisit:** when a repository's history is too long to index whole on first use (index a bounded depth and say so); when a migration below 20 records, or a large Change that is no migration, proves to crowd an answer (move the threshold, or make it a setting); when a Change's `covers_records` can no longer tell a migration from other work (record it on the Change); or when a harness offers a session identity every harness shares.

## Options Considered

### Index the trailers beside the files, answer many subjects in set-based queries, normalized and manifest first (chosen)

The context tool's own index gains the commit tables, refreshed from git with the files; every command takes many subjects; several subjects answer as edges and items, each item once.

**Advantages**

- One index, one refresh and one query layer: a file's Changes, the records they cover and the records' own relations join in the same queries.
- The query count is fixed by the question, not by how many subjects it is asked about; on the kernel a hundred files took 23 queries, as one did.
- Each item appears once however many subjects reach it, so the answer for a hundred files made by nine Changes is about 2% of the hundred separate answers.
- No metadata in code files: the history the commits already carry is the source.

**Disadvantages**

- The first refresh after cloning reads every commit's paths, once; later refreshes read only new commits.
- A many-subject answer reads differently from a one-subject answer, so a reader learns two forms.

### Read each record's versions one record at a time

**Advantages**

- The version index's existing one-record functions serve as they are.

**Disadvantages**

- The query count grows with the records covered or cited, the N+1 pattern this Decision removes from every other answer.

### List a migration Change's records like any Change's, or count them whatever the size

**Advantages**

- Listing keeps one form for every Change; counting always is simpler still.

**Disadvantages**

- Listing a large migration fills an answer with records whose texts say nothing of the decision; counting a migration of three records hides what costs almost nothing to show.

### Ask git at query time, per call

Run `git log` for the subject paths on each call, with no commit tables.

**Advantages**

- Nothing new to keep in the index.

**Disadvantages**

- Every call pays for a history walk, and joining its result to the records' relations would happen outside the index, one subject at a time.
- Renames, squash commits and merges would be handled again by every caller.

### Write the Change into each code file, or into a sidecar file per path

**Advantages**

- A file's Change could be read without history.

**Disadvantages**

- It duplicates what the trailers state, drifts whenever a commit forgets it, and puts metadata into code files, which the ruling this follows refused.

### Keep one subject a call and let the caller loop

**Advantages**

- No change to any command's answer.

**Disadvantages**

- The N+1 pattern stays, and the repeated items cost tokens in proportion to the subjects: about 1.6 million tokens for the hundred-file sample against about 33,000.

## Consequences

A session changing code sees the Changes that made it, with the Decisions and standards they covered and conformed to, from one call, and can ask about every file it touches at once. Every command that takes a subject accepts many, and the many-subject form is normalized. `gather` now gives the manifest by default; a caller that relied on the texts in the same answer adds `--text`. The index's schema changed, so each repository's index is rebuilt once on first use. Every version question reads the version index set-based, so its query count holds however many records are asked about, and comparing a record's versions costs the diffs. An item keeps its identity across renames. A migration Change no longer crowds an answer, a squash of several Changes is told apart where squash merging is on, and commits before trailers stay visible as one item. The index's schema changed again for the squash split, so each index is rebuilt once more.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
