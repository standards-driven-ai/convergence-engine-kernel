---
guideline_uuid: 1eb4b3e0-d182-4daf-90a5-63a09e7d92de
guideline_slug: finding-context
title: "Finding Context"
record_schema_version: 3
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d, record_title: "The context tool answers questions about a record whole, and the review battery uses it"}
  - {record_kind: decision, record_uuid: 432ca2fd-9c13-410b-82f8-374385b0f3a2, record_title: "The context tool shows what changed in a living record since it was cited"}
---

# Finding Context

How a session, a subagent or a reviewer finds what a piece of work needs: the records and files that govern it, cite it or are changed by it. Read it before gathering context for any change, and before writing an agent's instructions. Why it is shaped this way: `decision:2026-12-06-the-context-tool-answers-record-questions-whole`.

## Ask the Tool by Task

`engine-context-retrieval` (run as `task context -- <command>`, or `uv run --frozen engine-context-retrieval <command>` from the repository root) answers from an index it brings up to date from the files before every command. A subject is a record ID (`kind:slug`), a former ID, a UUID or a path.

| The question | Command | What the answer holds |
| --- | --- | --- |
| What must this change follow? | `governs <subject>` | Stated: typed governance fields, the kind's `governed_by` in `record-kinds.yaml`, and every later record that changed one of those (certain). By kind: the kind's declaration, its definition's section in `artifact-types/registry.md`, its template. Names it: governing records that cite it (a guess; read to confirm) |
| What refers to it? | `cited-by <subject>` | Every resolved link, and every file a `grep -F` for its ID, UUID or path finds, by construction; its title as a phrase |
| What may a change to it reach? | `reach <subject>` | What it governs (by field or by kind declaration) and checks, its later records, everything that cites it |
| What does it lead to? | `trace <subject> --depth N`, `--within <glob>` or `--follow <field>`, alone or together | Files reached by following its citations outward, as far as the stopping rule says; refused without one |
| What does it state a relationship with? | `trace <subject> --follow <field>` (repeatable; with `--depth` to stop sooner) | The records reached by following only the named typed fields, such as an endpoint specification's `serves_screens`, to their end; a field no kind in force declares as a link is refused |
| What changed in a living record since it was cited? | `since-cited <subject>` (`--field <field>`, repeatable, to keep one field's citations) | For each citation in its front matter of a living record: the text at the version cited, the current text, the diff, and the Changes between, each marked altering or correcting (§ Following a Citation to a Living Record) |
| Everything one kind of work needs, with the text | `gather <recipe> <subject>` (`recipes` lists them) | One bundle: a manifest with the reason for each item, then each item's text, only the governing section where that is all the work needs |
| What is written about a subject in words? | `topic "<words>"` | A candidate set, never a complete answer: ranked matches, literal matches, one link out of the best ten, and the other passes of their working-paper folders |

`find "<words>"`, `show`, `read <subject>` and `run-sql` complete the set. `read` gives a record whose kind declares `read_whole` (a Decision) whole, however long; another long file gives its outline first, and `--section <heading>` gives one section.

## Following a Citation to a Living Record

A living record (its kind's `shape` is `living` in `record-kinds.yaml`) is edited in place, so the text a citation was read at may not be the text that stands now. `since-cited <record>` reads each reference object in the citing record's front matter and, for each living record cited, gives:

- **the text at the version the citation names**, read at the merged commit its read point resolves to (`guideline:versioning` § Citations);
- **the current text**, this checkout's file;
- **a unified diff** from the one to the other, or "unchanged";
- **the Changes between**, from the version index: each Change covering the record that reached the default branch after the cited version, with its UUID, its title, the commit where it reached the branch, and its effect marked **altering** or **correcting** (any other effect by its own name). An edit in this checkout not yet merged shows in the diff with no Change listed.

Where there is no version to compare, it says why and gives the current text alone: the citation and its result name no version; the version is **pending** (its `read_after_change_uuid` names a Change not yet on the default branch); or it is **not resolvable** (a commit off the default branch's first-parent line, or a file git cannot find there). A sealed record gets no view, since its text never changes; a record held by a workspace or another repository is left to its holder. Where history is missing (a shallow clone), it fails closed and names the command to run, as `engine-versions` does. `trace --follow` names `since-cited` when it reaches a living record. Only `versions.queries.cited_commit` reads a citation's version, for this view and the stale check alike. Why: `decision:2026-12-15-the-context-tool-shows-what-changed-in-a-living-record-since-it-was-cited`.

## What the Tool Reads

- **Links by declared type.** A field the record-kinds declaration types `reference`, `references` or `paths` is a link; a kind's status is its vocabulary field named `standing` or `…_status`; a sealed record's standing is computed. A kind's `governed_by` in `record-kinds.yaml` is what governs every record of the kind; a record's own `governed_by` field (on each kind `record-kinds.yaml` declares it for) what governs that record alone; a guardrail's `enforces` the standards it checks, which `governs` and `reach` read from the other end, and its `mechanism` the files that carry it out.
- **The kinds in force where a file sits.** A file is read by the kernel's kinds, the selected standard modules' and the repository's own; inside a project (a directory with its own `selected-modules.yaml`) also by the project's standard modules' and its own `record-kinds.yaml`, which never apply outside it (`guideline:engine-extensions` § Declaring the Engine's Own Kinds).
- **The pinned kernel's records.** In a repository that installs the kernel as a package, the records that package carries are indexed in an index of their own beside the repository's, and every answer covers both. A kernel file's path is read from the repository's root, so it opens as written. Where both declare a record ID, the ID names the repository's own record; the kernel's is reached by its UUID or path.
- **One ranking across indexes.** `topic` and `find` rank files over every index answered as one index holding all of their files would, with statistics summed over all of them; each index's own scores are never merged, since that ranks a file by which index holds it.
- **Considerations** are stated by a consideration record in the working-paper folder (`artifact-types/registry.md` § Consideration): its `earlier_pass` sets the passes and its `prior_work` adds the earlier work `topic` spreads to. A folder with no record is inferred from folder names (`name`, `name-2`). Each `topic` member says which.
- **Topics** use no model judge, summary field, embeddings or query rewriting; inflections are a last, separate tier.
- **The index is a cache of the files**, git-ignored and brought up to date from git before every command (the commit last indexed, `git status`, blob IDs). A file it does not read (binary, a lock file, too large, holding a secret) is named in the answer, never dropped silently.
- **Every call is logged** in the index's ignored directory, which `misses` reads.

## What Each Kind of Work Needs

Without the tool, gather the same by hand; this list is what the tool's answers are checked against.

- **Changing a record:** the record; what governs it and every later record that revised, extended, superseded or retired that; its kind's declaration, definition and template; and, after the change, what cites it (`gather edit-record <subject>`).
- **Renaming, removing or splitting a record or a section:** everything that cites it, by ID, UUID, path and title (`cited-by`, `gather change-impact <subject>`).
- **Adding a citation:** the cited record, read at the section cited.
- **Reviewing a change:** the review context's § What the Change Touches, then the owners the checklist names, each read through the tool. A reviewer reads the repository only through `engine-context-retrieval`, which its agent definition allows among its shell commands, one lookup a call: offered as an option, reviewers never called it and read files by hand instead; required, they made most lookups through it with no fewer findings.

## Rules

1. **Ask the tool first** for any question about a record. Search with Grep only for an exact string in a file you are editing or reading, or after `topic` for a subject no record names.
2. **Trust a complete answer, and say what a partial one covered.** Each answer ends with its coverage. A record answer is complete over what the files state; a topic set never is. Never report that nothing else exists from a topic set.
3. **Pass a complete answer on whole.** When the tool answers a record question for another agent's work, hand that agent the answer with its tiers; never ask a gathering agent to choose from it.
4. **A gap gets a fix.** When a session needed something the tool did not give, it adds the recipe step, field or `governed_by` entry in the same change, or records a backlog item. `misses --since <time> --base <commit>` lists the files a change touched that no call gave.
5. **Write relations where the tool can read them.** A relation stated only in prose is invisible to `governs` and `trace`: put it in the typed field named for that relationship, declaring one on the record's kind when none fits yet (`artifact-types/registry.md` § The Record Header, rule 11). The kernel's own relationship fields are declared in `record-kinds.yaml`, such as `supersedes`, `revises`, `governed_by` and, for a record cited without being changed, `cites_{plural of its kind}` (`cites_decisions`), and each kind's template states those it declares; a guardrail's `mechanism` holds the paths that carry it out, and any other record names a file that is not a record in its prose (`backlog:citing-a-file-that-is-not-a-record`). When the relation holds for every record of a kind, it goes in that kind's `governed_by` instead, never in both. Lint warns on a sentence in a record that states such a relation with no field naming the record (`RELATION_IN_PROSE`); a flag that names no relation is reworded or left, since the check advises.
6. **Cite a record by its current name.** After a rename, every record citing a former name is updated in the same change (`REF_FORMER_NAME`, blocking); the tool still answers a question asked by a former name, from git's renames.
