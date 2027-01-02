---
decision_uuid: fcee6b00-3492-493a-bb92-6bc199cbabe5
decision_slug: 2026-12-22-the-context-tool-follows-files-to-their-changes-and-answers-many-subjects-at-once
title: "The context tool follows files to the Changes that made them, and answers many subjects in one normalized call"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-12-22
concerns: [efficiency, change-control]
decision_form: weighed
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2027-01-01, stated_at: "2027-01-01T01:31:53Z"}
extends:
  - {document_kind: decision, document_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d, document_title: "The context tool answers questions about a document whole, and the review battery uses it"}
cites_decisions:
  - {document_kind: decision, document_uuid: 5f9f2d1b-4859-42c0-9da2-4dfdb027db2d, document_title: "A squash commit carries a trailer for each Change, and Changes store their paths only where squash merging is on"}
cites_guidelines:
  - {document_kind: guideline, document_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de, document_title: "Finding Context", version: v1+720e4b}
  - {document_kind: guideline, document_uuid: 92f9f085-c420-4398-acd4-f473bccdba67, document_title: "Changes and Commits", version: v1+957424}
---

# The context tool follows files to the Changes that made them, and answers many subjects in one normalized call

## Challenge Statement

Every commit names its one Change by a `Change-UUID` trailer (`guideline:changes-and-commits` § Which Change a Commit Belongs To), and a Change names the documents it covers, the standards it conforms to, the Assumptions it relies on and the objections it resolves. The context tool read none of it: its index held the files, never the history, so it could not go from a code file to the Changes that made it, and no recipe gathered a Change with what it relates to. A session changing code had to run `git log`, read each trailer, find each Change record and follow its fields by hand, so it seldom learned which Decisions and standards the code it was changing had been made under.

The tool also took one subject a call. A question about a hundred files took a hundred calls, each running its own queries (an N+1 pattern), and their answers repeated what they shared: on the kernel's own history, a hundred files made by nine Changes gave 6,373,211 characters (about 1.6 million tokens) and 2,292 queries asked one at a time, against 130,391 characters (about 33,000 tokens) and 23 queries asked once (measured on the branch that adds this, 2026-12-22). The same holds for every command that takes a subject, not only files.

Once it answered many subjects at once, an `artifact` answer was still large, and mostly with what was not asked. Each commit was an items row listing every path the commit changed, and an edge from its Change besides; a commit made by a migration changes hundreds of paths. On the kernel at commit `7176bb8` (2026-12-29), `gather artifact` over 29 files gave 168,391 characters (about 42,000 tokens), 141,233 of them in 214 commit rows. `--known <session>` left out only texts, and an `artifact` answer is a manifest with no texts, so asking about three more files later in the same session gave 82,231 characters with `--known` and without.

With commits folded and cut to the asked paths, the answer still held much nobody asked: at commit `1dc37bd` (2026-12-31), `gather artifact` over 29 files gave about 11,200 tokens, over 3 files about 4,100, of which commit lines, each Change's covered documents and the standards it conformed to were most; the manifest had no bound; and looking up one Assumption's files took `gather edit-document`, about 2,900 tokens for 12 files and 3,800 for 30, most of it the governing documents' manifest. A migration's touch, which says nothing of what a document means, was still listed: a Change that only migrated a file was among the Changes that made it, and a since-cited view listed the migrations between and showed their edits in its diff.

## Decision

The context tool reads commit trailers, answers questions about many subjects in one call, and gives each item once (`guideline:finding-context` § Ask the Tool by Task, § Asking About Many Subjects at Once).

- **The index holds the history.** Each commit HEAD reaches, the Changes it names (by trailer, or for a commit with none by the Change records it adds, as a squash does), the paths it changed (for a merge, the paths it resolved) and each rename, brought up to date from git with the files: only the new commits when the HEAD last read is an ancestor, all of them otherwise. Nothing is written into code files.
- **`gather artifact <path|directory|glob…>`** gives the Changes that made those files, newest first: every Change named by a commit that changed the path or a name it had before a rename (up to that rename), and every Change whose `covers_documents` names it; and the Assumptions each file was committed under. Nothing else by default: each Change's bundle is `gather change`, which takes many.
- **`gather assumption <assumption…>`** gives only the files committed under the Assumption, each by its path with its first commit and whether it is present, moved or gone; `gather edit-document` lists the same beside the document's bundle.
- **`gather change <change…>`** gives a Change's bundle: its record; each document it covers with the effect and the version that effect gave (`v{n}` once merged, the pending form while open, none for a migration); each standard in `conforms_to` at the version it names; its `relies_on_assumptions` and `resolves_objections`. Its commits only with `--commits`, patches only with `--diffs`.
- **`edit-document` and `change-impact` list the Changes that made the subject**, so bundles not aimed at Changes include them.
- **Every command that takes a subject takes many**: `governs`, `cited-by`, `reach`, `trace`, `since-cited`, `show`, `read` and `gather`. The whole subject set is resolved and answered in set-based queries, so the query count does not grow with the subjects; a test holds it.
- **Several subjects give one normalized answer**: an edges table, from each subject to each item (and from a Change to what it relates to), with the relationship and the version, grouped so edges sharing all but their source, then all but their target, are one row; and an items table holding each item exactly once. One subject answers as before.
- **A decided set comes with its texts, an exploratory set as a manifest.** Each recipe declares its `item_set`. A decided set, whose work needs every text its steps take whole (`edit-document`, `change`), gives them in the same call within a text budget in estimated tokens, the group's advanced setting `advanced.context_text_budget_tokens` (default 4,000); over the budget it gives the texts of the first steps that fit, whole steps in order, and a manifest of the rest. An exploratory set, whose work chooses from what it lists (`change-impact`, `artifact`), gives the manifest first: IDs, titles, standings, versions, edges and an approximate size for each item. `--text` gives every text and `--manifest` none, whichever the set; `read <item…>` gives many items' texts in one answer. The call log keeps each budgeted call's budget, the tokens of every text its steps take and of those given, and the items withheld, which is what the budget is tuned from.
- **A session is a name its caller chooses.** `--known <session>` on `read` and `gather` lists an item whose text an earlier call naming that session delivered, unchanged, by ID only; the call log keeps each call's deliveries under the name, with a digest of each text, so a changed text is delivered again.
- **Items are kept by UUID and shown by ID.** A document's item, and what a session holds of it, is keyed by the document's UUID (with its section, where only one is meant); the answer displays its `kind:slug`. A file that is no governed document is keyed by its path, a commit by its hash.
- **Versions are read set-based.** Every version question the tool asks (the version each Change gave each document it covers, each citation's version for `since-cited`, each version `read` is asked for) reads the version index once for all the documents asked about, in a fixed number of queries; a test holds it. `read <record>@<version>…` names a document at versions: one is given whole and each other as a unified diff from it, from the current text when the document is also named without a version (the latest), else from the version `--against` names or the newest named; `--whole-versions` gives each version whole.
- **A migration Change is counted.** A Change whose `covers_documents` holds any `migrated` entry gives them as a count, however few, not one item each, and its item says it is a migration Change whose migrated texts need no reading; `--migrations` lists them. Its other covered documents are listed as any Change's. Any other large set is held to the text budget, measured by the estimated tokens of its texts together, not by its number of files.
- **What only migrated a document is left out.** A Change that only migrated a subject (it covers the subject's document as `migrated` alone, or every document it covers is `migrated`) is left out of the Changes that made it, and counted. A since-cited view leaves out the migrations between and each diff hunk only they made (every line it removes a migration removed, every line it adds a migration added), both counted; a hunk mixing other edits is kept whole. `--migrations`, on `gather` and `since-cited`, gives them, and `engine-versions diff <record> <change>` gives one migration's diff.
- **A squash is split by each Change's paths.** Where squash merging is on (`squash_merge_allowed`), a commit naming several Changes gives each path only to the Changes whose stored `changed_paths` list it; elsewhere a commit's paths belong to every Change it names, as before.
- **Commits before trailers are one item.** Every commit that changed a subject and names no Change is grouped as one `before Changes` item, with an edge from each subject it changed and the hashes `read` takes; no Change is inferred for them.
- **Commits come on request, a line under their Change, naming the paths asked about.** Commit rows are given only with `--commits` (or `--diffs`, which adds their patches). The manifest folds each Change's commits under it, one line each (hash, summary, date, paths), never an items row and an edge apiece. Where the answer was asked about paths (`gather artifact`, or any `made-by` step), a commit's line names only the asked paths it changed, each with the sections it altered, and a count of its other paths; the Change's commits that changed none of them are a count in its heading. Elsewhere (`gather change`) a line gives the count of its paths. Nothing returns every path of every commit; `read <hash>` gives one commit's patch.
- **A manifest is held to a budget.** `gather` lists the manifest's rows (edges, then items, then commit lines) until the next would pass the group's advanced setting `advanced.context_manifest_budget_tokens` (default 3,000 estimated tokens), and counts the rows left out by kind; `--all-rows` lists them for one call. The answer that leaves rows out carries the friction-disclosure notice (`guideline:configuration`): the default can be changed in settings, and raising it risks answers longer than a harness shows inline. A row left out is not logged as held by a `--known` session.
- **A session holds the manifest rows it was listed.** With `--known <session>`, `gather` logs a digest of each manifest row it lists (each item row, each edge, each Change's heading and commit line), and a later call of the same session leaves out a row it was listed unchanged and says how many of each kind it left out. A changed row has another digest and is listed again; the rows still shown name what was left out by key.

## Rationale

Git history and the trailers already state which Change made each file; the tool only had to read them where it reads everything else, so the answer stays as fresh as the files and costs no new document or field. Reading the trailers into the same index as the files keeps one refresh, one cache and one place to query, and lets a file's Changes join its documents in the same set-based queries.

The cost of a context call is the tokens it returns, and most of what a hundred one-subject answers return is the same few Changes and documents again. A normalized answer states each relationship once as an edge and each item once, so its size grows with what is distinct rather than with the number of subjects; grouping edges keeps a hundred subjects made by one Change, or one Change covering a hundred documents, to one row. Answering the set in set-based queries removes the N+1 pattern from the tool itself, which is what lets a session ask a hundred subjects at once without waiting a hundred times as long. Giving the manifest first lets a session see sizes before it pays for texts, and fetch only the texts it needs in one more call; that suits a set the session chooses from. Where the recipe already decides that the work needs its texts, a manifest first only costs a second call that always follows, so a decided set gives its texts in the same call. A budget keeps that one call within what a session can take in: past it, the first steps' texts, which the recipe orders by how much the work depends on them, still arrive whole, and the rest wait in the manifest. Measured on the kernel (2026-12-28, every document with `edit-document`, every Change with `change`): the subject's own text, the first step, is at most 3,034 tokens for 90% of documents and 3,887 for 95%; the governing documents whole, the second step, bring the median to 30,824 tokens; the manifest alone is 9,389 characters at the median and 17,046 at the 95th percentile. Claude Code, the harness the kernel runs in today, shows a command's output inline up to about 30,000 characters by default, and past that only a 2,000-character preview and the path of a file holding the rest (code.claude.com, "Tools reference" § Output limits, https://code.claude.com/docs/en/tools-reference, read 2026-12-28; its default and the most it can be raised to, 150,000, are under `BASH_MAX_OUTPUT_LENGTH` in "Environment variables", https://code.claude.com/docs/en/env-vars, read 2026-12-28). A budget of 4,000 tokens gives the subject's text for 310 of 326 documents and 14 of 16 Changes, and keeps 320 of 326 and 16 of 16 answers inline; 2,000 gives the subject for only 268 documents, while 6,000 gives it for 320 but keeps only 312 answers inline and 8,000 only 287. The default is that knee, and the setting is advanced, as a safe default is (`guideline:configuration` § Presented or Advanced); a group whose harness shows more raises it. The call log says whether it is right: a withheld text that a later `read` in the same session asks for shows the budget too small for that work, and an answer longer than the harness shows inline shows it too large.

Keying an item by its UUID makes the same document one item, and one delivered text, whichever name or path reached it and across a rename; showing its ID keeps the answer readable. Versions follow the same rule as subjects: a set-based reader keeps the cost of a question fixed by the question, and giving one version whole with the others as diffs costs what changed, not each whole text again. A migration touches documents mechanically, so listing each migrated document costs tokens and says nothing of what the Change decided: on the kernel's own history, one migration Change made 64% of the items of a hundred-file answer. That holds for a migration of three documents as for one of two hundred, so a migration is counted whatever its size, and a flag lists the documents for the rare work that needs them; size alone is the budget's concern, and the budget measures what the texts cost, not how many files hold them. A squash keeps no commit per Change, but where squash merging is on each Change stores its `changed_paths` (`decision:2026-12-15-squash-commits-carry-a-trailer-per-change-and-changes-store-paths-only-where-squash-is-on`), which tells the Changes in one squash apart. A commit made before trailers names no Change, and inventing one from dates would state what no record states; grouping them as one item keeps them visible at the cost of one row.

A commit's paths other than the asked ones are what `read <hash>` exists to give; in an answer about files they are noise, and a migration's commit makes them most of it. Folding commits under their Change removes the empty columns of an items row and the edge that only said which Change a commit belongs to, and counting a Change's commits that changed no asked path keeps the count without the lines. Measured on the kernel at commit `7176bb8` (2026-12-29), with sizes estimated at four characters a token as the tool estimates them: `gather artifact` over 8 files went from 127,869 characters (about 32,000 tokens) to 19,141 (about 4,800); over 29 files from 168,391 (about 42,000) to 37,856 (about 9,500); three more files asked about after the 29 from 82,231 characters with `--known` or without, to 15,752 without and 10,547 with. A row digest rather than an item's identity decides what a session holds, because a row says more than which item it is: an item whose standing, version or size changed, or a commit line naming another asked path, is new to the session and is listed again.

The maintainer then ruled that an answer returns only the information the work needs. An agent about to change files needs the Changes and Assumptions behind them; which documents each Change also covered, which standards it conformed to and which commits made it are what a later call asks for once the agent knows which Changes matter, and `gather change` takes them all in one call. An overturn needs only the files committed under the Assumption, each where it is now. Measured on the kernel at commit `1dc37bd` (2026-12-31; a scratch clone holding one Assumption, with 12 and with 30 files committed under it, for the lookup), in tokens estimated at four characters each: `gather artifact` over 29 files fell from about 11,200 to 2,800, over 3 files from about 4,100 to 550; the 3 files asked after the 29 in one `--known` session from about 2,800 to 490, and the 29 asked again from about 730 to 270; one Assumption's files, 12 of them, from about 2,900 to 450, and 30 from about 3,800 to 840. The manifest budget's default is set beside the text budget's: 3,000 tokens of rows and 4,000 of texts come to 28,000 characters, inside the 30,000 a harness shows inline by default (the source is above), and the 29-file answer's rows, about 2,650 tokens, fit it whole. A budget withholds rows, so it carries the notice the configuration guideline requires of a default that adds friction; `--all-rows` and the count keep nothing hidden.

A migration moves a document to a new shape mechanically, so its touch says nothing of what the document means; listing it as a Change that made a file, or among the Changes since a citation, costs a reader a look that finds nothing, and its edits in a since-cited diff look like changes in meaning. A hunk is left out only when every line in it is one a migration removed or added, so an edit that later changed a migrated line, or sits beside one, stays in view; this compares lines, so it never needs to replay a migration over an old text. The migration's own diff stays one call away in the version tool.

A session cannot be read from the call: the tool sees no conversation, and several sessions may share one repository's log. Reading one from a harness would tie the kernel to that harness's identity, against vendor independence. So the caller names it, and the tool keeps the deliveries under that name; a digest of each text means a session is never told it holds a text that has since changed.

**When to revisit:** when a repository's history is too long to index whole on first use (index a bounded depth and say so); when the call log shows withheld texts read soon after in most sessions, or answers past the harness's inline limit (move the default); when a harness the kernel supports shows a different amount inline by default (move the default or let it follow the harness); when a Change's `covers_documents` can no longer tell a migration from other work (record it on the Change); when a session often needs the paths of a commit beyond those it asked about (name them again, or on request); when the call log shows rows past the manifest budget asked for soon after (raise it) or answers past the harness's inline limit (lower it); when sessions regularly follow `gather artifact` with `gather change` for every Change (give the bundles with a flag); when a migration's edit is found mixed into hunks often enough to hide meaning (split hunks by line); or when a harness offers a session identity every harness shares.

## Options Considered

### Index the trailers beside the files, answer many subjects in set-based queries, normalized and manifest first (chosen)

The context tool's own index gains the commit tables, refreshed from git with the files; every command takes many subjects; several subjects answer as edges and items, each item once.

**Advantages**

- One index, one refresh and one query layer: a file's Changes, the documents they cover and the documents' own relations join in the same queries.
- The query count is fixed by the question, not by how many subjects it is asked about; on the kernel a hundred files took 23 queries, as one did.
- Each item appears once however many subjects reach it, so the answer for a hundred files made by nine Changes is about 2% of the hundred separate answers.
- No metadata in code files: the history the commits already carry is the source.

**Disadvantages**

- The first refresh after cloning reads every commit's paths, once; later refreshes read only new commits.
- A many-subject answer reads differently from a one-subject answer, so a reader learns two forms.

### Read each document's versions one document at a time

**Advantages**

- The version index's existing one-document functions serve as they are.

**Disadvantages**

- The query count grows with the documents covered or cited, the N+1 pattern this Decision removes from every other answer.

### Count a migration Change's documents whatever their number, with a flag to list them (chosen)

**Advantages**

- One rule for every migration, with no threshold to tune; the count says what the documents are, and the flag gives them when the work needs them.

**Disadvantages**

- A migration of three documents is counted though listing it would cost little.

### Count a migration only from a fixed number of documents (20), or from a setting

**Advantages**

- A small migration is shown in full without a flag.

**Disadvantages**

- A number of files says little about cost, and a threshold is one more value to justify and tune; the text budget already limits what a large set costs, by its tokens.

### Give a decided set's texts in one call within a token budget, an exploratory set's manifest first (chosen)

Each recipe declares its set; the budget is an advanced setting of the group's configuration; `--text` and `--manifest` override it.

**Advantages**

- Work that always needs the texts gets them in one call, and the budget keeps that call within what the session is shown inline.
- The budget is measured in the tokens the session pays for, and the call log records what is needed to tune it.

**Disadvantages**

- A recipe author must say which set a recipe is; a decided set over the budget still needs a second call for the rest.

### Manifest first for every recipe

**Advantages**

- One form for every answer; the session sees sizes before it pays for any text.

**Disadvantages**

- For work that needs every text the recipe takes, the second call always follows, so the manifest costs a turn and saves nothing.

### Every text in one call for every recipe, or a budget counted in files

**Advantages**

- One call for every answer; a file count is easy to state.

**Disadvantages**

- Texts the work only chooses from are paid for in full; a long answer passes what the harness shows inline, which leaves the session a preview and a file. A file count says nothing of size: one guideline can outweigh ten registries.

### Fold commits under their Change, name only the asked paths, and let `--known` cover manifest rows (chosen)

**Advantages**

- The answer about files names what was asked: on the kernel, the 29-file answer fell to 22% of its size and the 8-file answer to 15%.
- A later call of the session costs what is new to it, not the whole manifest again.
- Nothing is lost: every commit is still counted under its Change, and `read <hash>` gives the rest.

**Disadvantages**

- A session that needs a commit's other paths asks again, with `read <hash>`.
- The call log grows by a digest for each row a `--known` call lists.

### Keep every path of every commit as an items row

**Advantages**

- One call gives each commit whole, with no second call for its other paths.

**Disadvantages**

- Most of an answer about files is paths nobody asked about: 84% of the 29-file answer on the kernel.

### Give the Changes and Assumptions by default, commits on request, with a budget past which rows are counted (chosen)

**Advantages**

- The smallest answer that serves the work: on the kernel, about a quarter of the folded answer for 29 files and an eighth for 3; an Assumption's files in a sixth of `edit-document`'s answer.
- A stated limit keeps any answer inline, and says what it left out.

**Disadvantages**

- A session that needs a Change's covered documents or standards asks `gather change` in a second call.
- A budget is one more default, and a setting, to tune.

### Keep each Change's bundle in the answer about files, with commits on request

**Advantages**

- One call gives the standards each Change conformed to.

**Disadvantages**

- Each Change's covered documents and standards were most of what was left of the 29-file answer, and an agent needs them only for the Changes its work keeps to.

### List migrations as any Change, and show their edits in the diff

**Advantages**

- Nothing is filtered, so no rule decides what a reader sees.

**Disadvantages**

- A migration's touch says nothing of meaning, yet costs a look in every answer that lists it.

### Let `--known` cover manifest rows by item identity

**Advantages**

- A smaller log: one key for each item, not a digest for each row.

**Disadvantages**

- A row whose item changed (its standing, version or size), or a commit line that now names another asked path, would be left out as held, so the session would miss the change.

### Ask git at query time, per call

Run `git log` for the subject paths on each call, with no commit tables.

**Advantages**

- Nothing new to keep in the index.

**Disadvantages**

- Every call pays for a history walk, and joining its result to the documents' relations would happen outside the index, one subject at a time.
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

A session changing code sees the Changes that made it from one call, and the Decisions and standards they covered and conformed to from one more, and can ask about every file it touches at once. Every command that takes a subject accepts many, and the many-subject form is normalized. `gather` gives the manifest by default for an exploratory recipe and a decided recipe's texts within the budget; a caller that needs every text in the same answer adds `--text`. The index's schema changed, so each repository's index is rebuilt once on first use. Every version question reads the version index set-based, so its query count holds however many documents are asked about, and comparing a document's versions costs the diffs. An item keeps its identity across renames. A decided recipe's texts arrive in the call that asks for them, within the group's budget, and an exploratory recipe's manifest first; a repository's own recipes declare their set. A migration Change no longer crowds an answer, and its documents are listed only on request; a squash of several Changes is told apart where squash merging is on, and commits before trailers stay visible as one item. The index's schema changed again for the squash split, so each index is rebuilt once more. An answer about files names, for each commit, only the asked paths it changed, and folds commits under their Change; a session naming itself with `--known` is not listed a manifest row twice unchanged. A session needing a commit's other paths asks `read <hash>`. Commits come only with `--commits`, an Assumption's files with `gather assumption`; a manifest past its budget counts the rows it left out; and what only migrated a document is left out unless `--migrations` asks for it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
