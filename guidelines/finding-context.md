---
guideline_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de
guideline_slug: finding-context
title: "Finding Context"
record_schema_version: 3
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d, record_title: "The context tool answers questions about a record whole, and the review battery uses it"}
  - {record_kind: decision, record_uuid: 432ca2fd-9c13-410b-82f8-374385b0f3a2, record_title: "The context tool shows what changed in a living record since it was cited"}
  - {record_kind: decision, record_uuid: fcee6b00-3492-493a-bb92-6bc199cbabe5, record_title: "The context tool follows files to the Changes that made them, and answers many subjects in one normalized call"}
---

# Finding Context

How a session, a subagent or a reviewer finds what a piece of work needs: the records and files that govern it, cite it or are changed by it. Read it before gathering context for any change, and before writing an agent's instructions. Why it is shaped this way: `decision:2026-12-06-the-context-tool-answers-record-questions-whole`.

## Ask the Tool by Task

`engine-context-retrieval` (run as `task context -- <command>`, or `uv run --frozen engine-context-retrieval <command>` from the repository root) answers from an index it brings up to date from the files and from git before every command. A subject is a record ID (`kind:slug`), a former ID, a UUID or a path. Every command that takes a subject takes many: `governs`, `cited-by`, `reach`, `trace`, `since-cited`, `show`, `read` and `gather`.

| The question | Command | What the answer holds |
| --- | --- | --- |
| What must this change follow? | `governs <subject>` | Stated: typed governance fields, the kind's `governed_by` in `record-kinds.yaml`, and every later record that changed one of those (certain). By kind: the kind's declaration, its definition's section in `artifact-types/registry.md`, its template. Names it: governing records that cite it (a guess; read to confirm) |
| What refers to it? | `cited-by <subject>` | Every resolved link, and every file a `grep -F` for its ID, UUID or path finds, by construction; its title as a phrase |
| What may a change to it reach? | `reach <subject>` | What it governs (by field or by kind declaration) and checks, its later records, everything that cites it |
| What does it lead to? | `trace <subject> --depth N`, `--within <glob>` or `--follow <field>`, alone or together | Files reached by following its citations outward, as far as the stopping rule says; refused without one |
| What does it state a relationship with? | `trace <subject> --follow <field>` (repeatable; with `--depth` to stop sooner) | The records reached by following only the named typed fields, such as an endpoint specification's `serves_screens`, to their end; a field no kind in force declares as a link is refused |
| What changed in a living record since it was cited? | `since-cited <subject>` (`--field <field>`, repeatable, to keep one field's citations) | The versioned view of each living record it cites, described in `since-cited --help` (§ Following a Citation to a Living Record) |
| Everything one kind of work needs | `gather <recipe> <subject…>` (`recipes` lists them; `--text` adds the texts; `--since-cited` adds the since-cited view of the subjects' citations) | A manifest: the edges from each subject to what it needs, with the reason, and each item once with its ID, title, standing, version and size; with `--text`, each item's text, only the governing section where that is all the work needs |
| Which Changes made these files, and what each did? | `gather artifact <path\|directory\|glob…>` | The Changes of every commit that changed each path, under any name it had, and every Change whose `covers_records` names it, newest first; each with its bundle as `gather change` gives it |
| What did this Change do, and what did it rely on? | `gather change <change…>` (`--diffs` adds each commit's patch) | The Change; each record it covers, with the effect and the version it gave; each standard in `conforms_to` at the version it names; its `relies_on_assumptions` and `resolves_objections`; its commits with the paths each changed. A migration Change says so, and gives its many migrated records as a count |
| The texts of items a manifest named | `read <item…>` (`--known <session>` leaves out what the session already holds) | Each item's whole text, or the section its key names, once; a commit's hash gives its patch |
| What changed in a record between versions? | `read <record>@<version>… [<record>]` (`--against <version>` names the base; `--whole-versions` gives each whole) | One version whole and each other as a diff from it: from the current text when the record is also named without a version, else from the newest version named (§ Reading a Record at Several Versions) |
| What is written about a subject in words? | `topic "<words>"` | A candidate set, never a complete answer: ranked matches, literal matches, one link out of the best ten, and the other passes of their working-paper folders |

`find "<words>"`, `show`, `read <subject>` and `run-sql` complete the set. `read` gives a record whose kind declares `read_whole` (a Decision) whole, however long; another long file gives its outline first, and `--section <heading>` gives one section.

## Asking About Many Subjects at Once

Ask one question about every subject it concerns in one call, never one call per subject: the tool reads the whole set in set-based queries, so their count does not grow with the subjects, and the answer holds each item once.

- **One subject** answers as each command always has. **Several** give one normalized answer: an edges table, from each subject to each item it reaches (and from a Change to what it covers, conforms to, relies on and resolves), with the relationship and the version; then an items table holding each item exactly once. A hundred files made by ten Changes name those ten Changes once each, and edges that share a relationship are one row.
- **Manifest first.** `gather` gives the manifest by default: each item's ID, title, standing, version and approximate size in tokens, and what `--text` would give for it. Read the manifest, then fetch the texts the work needs with one `read <item…>`, or ask `gather … --text` when the work needs them all.
- **Items are kept by UUID and shown by ID.** A record's item is kept by its UUID, so a renamed record stays one item and a session's delivered text stays known; the answer shows its record ID (`kind:slug`), which reads better, and a text block carries both. A file that is no record is kept by its path, a commit by its hash.
- **A session holds what it was given.** `--known <session>` on `read` and `gather` names an item whose text an earlier call naming the same session delivered, unchanged, by ID only; a changed text is delivered again. The session is a name the caller chooses, one per conversation (a UUID minted when it starts, say), and the tool logs each call's deliveries under it in its call log; it is never read from a harness or an environment variable, since the tool cannot tell which conversation a call belongs to and several share one repository's log. A session that loses what it was given, such as one whose earlier turns were compacted, starts a new name.

## Reading a Record at Several Versions

Name a record at a version as `<record>@<version>`, in the version form a citation uses (`v2`, or `v1+{tag}` while its Change is open), and name it several times to compare versions: `read guideline:x@v1 guideline:x@v3 guideline:x`. Versions are read set-based: every version of every record named is resolved in a fixed number of queries on the version index, never one per record, and every text in one read of git. The answer is lean by default: one version is given whole (the base), and each other as a unified diff from it.

- **The base** is the version `--against` names; else the current text (the latest), when the record is also named without a version; else the newest version named.
- **`--whole-versions`** gives each version's whole text instead, for work that needs them all.
- A version the record never had, or one whose Change has not reached the default branch, is named in the answer with the reason, and the call exits as not found.

## Following a Citation to a Living Record

A living record (its kind's `shape` is `living` in `record-kinds.yaml`) is edited in place, so the text a citation was read at may not be the text that stands now. Run `since-cited <record>` before relying on what a record cites from a living record: before applying a cited guideline or pattern, when reviewing work that cites one, and when a citation is reported out of date. Where the work also needs a `gather` bundle, add `--since-cited` to the `gather` call to get both in one answer; leave it off otherwise, since it costs tokens. In an engine, add `--kernel-clone PATH`, a local clone of the kernel holding the pinned commit, to see the history of the kernel's records it cites. What the view holds, and what it says where no version can be compared, is in `since-cited --help`. Only `versions.queries.cited_commits` reads a citation's version (`cited_commit` for one), for this view, `read <record>@<version>` and the stale check alike, and it reads every record asked about at once. Why: `decision:2026-12-15-the-context-tool-shows-what-changed-in-a-living-record-since-it-was-cited`.

## What the Tool Reads

- **Links by declared type.** A field the record-kinds declaration types `reference`, `references` or `paths` is a link; a kind's status is its vocabulary field named `standing` or `…_status`; a sealed record's standing is computed. A kind's `governed_by` in `record-kinds.yaml` is what governs every record of the kind; a record's own `governed_by` field (on each kind `record-kinds.yaml` declares it for) what governs that record alone; a guardrail's `enforces` the standards it checks, which `governs` and `reach` read from the other end, and its `mechanism` the files that carry it out.
- **The kinds in force where a file sits.** A file is read by the kernel's kinds, the selected standard modules' and the repository's own; inside a project (a directory with its own `selected-modules.yaml`) also by the project's standard modules' and its own `record-kinds.yaml`, which never apply outside it (`guideline:engine-extensions` § Declaring the Engine's Own Kinds).
- **The pinned kernel's records.** In a repository that installs the kernel as a package, the records that package carries are indexed in an index of their own beside the repository's, and every answer covers both. A kernel file's path is read from the repository's root, so it opens as written. Where both declare a record ID, the ID names the repository's own record; the kernel's is reached by its UUID or path.
- **One ranking across indexes.** `topic` and `find` rank files over every index answered as one index holding all of their files would, with statistics summed over all of them; each index's own scores are never merged, since that ranks a file by which index holds it.
- **Considerations** are stated by a consideration record in the working-paper folder (`artifact-types/registry.md` § Consideration): its `earlier_pass` sets the passes and its `prior_work` adds the earlier work `topic` spreads to. A folder with no record is inferred from folder names (`name`, `name-2`). Each `topic` member says which.
- **Topics** use no model judge, summary field, embeddings or query rewriting; inflections are a last, separate tier.
- **The index is a cache of the files**, git-ignored and brought up to date from git before every command (the commit last indexed, `git status`, blob IDs). A file it does not read (binary, a lock file, too large, holding a secret) is named in the answer, never dropped silently.
- **Commits and their Changes.** Every commit HEAD reaches, the Changes its `Change-UUID` trailers name (or, for a commit with none, the Changes whose records it adds, as a squash does), the paths it changed, and each rename, read from git as the files are (`guideline:changes-and-commits` § Which Change a Commit Belongs To). A merge's paths are those it resolved, never what it brought in. No metadata goes into a code file: git history and the trailers are the source. Where squash merging is on (`squash_merge_allowed`), a commit naming several Changes gives each path only to the Changes whose stored `changed_paths` list it, so a squash of several Changes tells them apart; turning the setting on or off reads the history again. A commit that names no Change (made before trailers, or where Changes are not required) is never given a made-up Change: every such commit is grouped in one `before Changes` item, with an edge from each subject it changed and the hashes `read` takes. In a shallow clone, the answer says history stops at its boundary.
- **Every call is logged** in the index's ignored directory, which `misses` reads, with the session a call names and the items whose text it delivered.

## What Each Kind of Work Needs

Without the tool, gather the same by hand; this list is what the tool's answers are checked against.

- **Changing a record:** the record; what governs it and every later record that revised, extended, superseded or retired that; every record it cites, in a field or in its text; its kind's declaration, definition and template; the Changes that made it; and, after the change, what cites it (`gather edit-record <subject>`).
- **Renaming, removing or splitting a record or a section:** everything that cites it, by ID, UUID, path and title, and the Changes that made it (`cited-by`, `gather change-impact <subject>`).
- **Changing code or any file that is not a record:** the Changes that made it, with the records each covers and the standards each conformed to, so the change keeps to what they decided (`gather artifact <path…>`). A migration Change is marked as one and its migrated records are counted, not listed, from 20 records: a migration touches records mechanically, so their texts say nothing of what it decided, and `read` on the Change lists them in its `covers_records` when the work needs them.
- **Adding a citation:** the cited record, read at the section cited.
- **Reviewing a change:** the review context's § What the Change Touches, then the owners the checklist names, each read through the tool. A reviewer reads the repository only through `engine-context-retrieval`, which its agent definition allows among its shell commands, one lookup a call: offered as an option, reviewers never called it and read files by hand instead; required, they made most lookups through it with no fewer findings.

## Rules

1. **Ask the tool first** for any question about a record. Search with Grep only for an exact string in a file you are editing or reading, or after `topic` for a subject no record names.
2. **Trust a complete answer, and say what a partial one covered.** Each answer ends with its coverage. A record answer is complete over what the files state; a topic set never is. Never report that nothing else exists from a topic set.
3. **Pass a complete answer on whole.** When the tool answers a record question for another agent's work, hand that agent the answer with its tiers; never ask a gathering agent to choose from it.
4. **A gap gets a fix.** When a session needed something the tool did not give, or could get it only one subject at a time, it fixes the tool in the same change: a recipe step, a field the index reads, a `governed_by` entry, or the tool's code; or it records a backlog item naming the fix. It never works around the gap by hand alone, and never changes a standard to fit what the tool does. `misses --since <time> --base <commit>` lists the files a change touched that no call gave.
5. **Write relations where the tool can read them.** A relation stated only in prose is invisible to `governs` and `trace --follow` (`trace`, `cited-by`, `since-cited` and `gather edit-record` still follow a citation written in the text): put it in the typed field named for that relationship, declaring one on the record's kind when none fits yet (`artifact-types/registry.md` § The Record Header, rule 11). The kernel's own relationship fields are declared in `record-kinds.yaml`, such as `supersedes`, `revises`, `governed_by` and, for a record cited without being changed, `cites_{plural of its kind}` (`cites_decisions`), and each kind's template states those it declares; a guardrail's `mechanism` holds the paths that carry it out, and any other record names a file that is not a record in its prose (`backlog:citing-a-file-that-is-not-a-record`). When the relation holds for every record of a kind, it goes in that kind's `governed_by` instead, never in both. Lint warns on a sentence in a record that states such a relation with no field naming the record (`RELATION_IN_PROSE`); a flag that names no relation is reworded or left, since the check advises.
6. **Cite a record by its current name.** After a rename, every record citing a former name is updated in the same change (`REF_FORMER_NAME`, blocking); the tool still answers a question asked by a former name, from git's renames.
