---
decision_uuid: 3e287bda-81d1-4713-8f9e-ccb5f2f7bd1d
decision_slug: 2026-12-06-the-context-tool-answers-record-questions-whole
title: "The context tool answers questions about a record whole, and the review battery uses it"
record_schema_version: 2
scope: repository
decided_on: 2026-12-06
concerns: [efficiency, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
cites_decisions:
  - {record_kind: decision, record_uuid: e3bac729-a027-4235-88ed-33ad12ddb359, record_title: "The review battery is a kernel tool, and each repository selects its guardrails"}
cites_backlog_items:
  - {record_kind: backlog_item, record_uuid: 84d7052e-f0a4-4be9-bbf5-ac648be46c56, record_title: "An incremental lint index keyed on git blob IDs"}
related_paths: [src/convergence_engine_kernel/context_retrieval, context-recipes.yaml, record-kinds.yaml, benchmarks/context_at_scale.py, templates/review-agents/checklist-reviewer.md.tmpl]
---

# The context tool answers questions about a record whole, and the review battery uses it

## Challenge Statement

Agents spend most of a review battery's time and tokens finding context, not judging it. Each reviewer starts cold, finds the guidance on how to navigate the records, then opens one file, then the next, and greps for what links to what; a grep misses something that a later step has to go back for. With up to 30 reviewers on one change, every one repeats the same search. A local index with recipes cut one engine's battery runs from well over 30 minutes to a few minutes. The kernel had no such tool: its own battery ran 28 reviewers for 635 seconds and 36,187,570 tokens on one change. That engine-local tool could not simply be copied: it reads only its own engine's field names, so 56 of the kernel's 58 typed links were invisible to it; it resolves each link by scanning every record, so its build grows with the square of the records (190 s at 10,000 files, almost all of it resolution); and each delete scans the whole full-text table. A first evaluation in the kernel did not recommend the tool over grep, and it never returned all of the relevant context.

Two considerations measured what the tool should be. On questions about a record (what governs it, what cites it, what a change reaches), task-shaped commands reached 0.97 to 1.00 of the answer in about half the tool uses of plain search (4.8 to 5.4 against 10.5), and only the tool that stated its completeness was right every time it claimed it (6 of 6). On a topic in words, no method measured picks out exactly the relevant files: a candidate set of about 250 files held 0.99 of them, and agents kept 0.53 to 0.75 of what they were shown.

## Decision

`engine-context-retrieval` is a kernel tool (`convergence_engine_kernel.context_retrieval`, run as `task context -- <command>`), and every engine gets it with its kernel pin.

- **Two contracts.** A question about a record gets the complete answer and says how it knows. A topic in words gets the whole candidate set, with the reason each file is there, and never claims completeness.
- **Task-shaped commands are the default path** (`governs`, `cited-by`, `reach`, `trace`, `gather`), with `topic` and `find` for questions with no subject record. The literal scan a grep would make is inside `cited-by`.
- **Links are read by declared type**, and a kind may declare `governed_by`, what governs every record of the kind. A registry, guardrail or procedure may name what governs it alone in its own `governed_by`, and a guardrail names the standards it checks in `enforces` and the files that carry it out in `mechanism`, each only where the relation is the record's own.
- **A consideration has a record** in the working-paper folder it describes, which every file there inherits, stating its earlier pass and the prior work it starts from; a folder with none is inferred from folder names, and the answer says which. Tools find the kind by its declaration as a folder record, not by its name.
- **Lint keeps the graph whole.** A record citing a renamed record by a former name is blocked, the former name resolved through the UUID its deleted file held; a sentence in a record that states a relation to a record no typed field names is a warning.
- **The index is a cache of the files**, brought up to date from git, with links resolved when read, so it scales without a quadratic build; a file it does not read is named, never dropped silently.
- **It reads every kind in force where a file sits, through the standard module loader lint uses**: a project's own kinds within that project (a project's declaration that lint refuses is left out, as lint leaves it out), and, in a repository that installs the kernel, the kernel's records from an index of their own beside the repository's.
- **Several indexes rank as one**: a topic or find over several indexes ranks each file as one index holding all of them would, with statistics summed over every index.
- **A Decision is read whole**: `read` gives a record of a kind declared `read_whole` whole, however long, and another long file its outline first.
- **The review battery uses it.** `engine-review write-context` adds what the change touches, reviewers read the repository through the tool, and their agent definitions allow its shell command.
- **Complete answers go to the worker whole.**
- **For a question about a record, ask the tool first**; for an exact string in a file being edited, plain search stays.
- **Every call is logged**, and `misses` sets what a change touched beside what the tool gave, so the saving is measured rather than estimated.

The commands, what each answer holds, what the tool reads and the rules for using it: `guideline:finding-context`.

## Rationale

The tool exists to make agents faster and cheaper by doing in one call what each agent would otherwise do in many turns. Where an engine had such a tool, its review battery runs fell from well over 30 minutes to a few minutes, which changed how quickly work could be iterated. Prompt caching softened the token cost of thirty agents repeating the same search, but the search itself is work a tool can do once. That saving holds only if agents can trust what the tool returns: if they have to fall back to exploring the file system anyway, costs grow again and people wait on agents stepping through files. So the contracts carry the weight: a complete answer on a record question, and an honest statement of coverage on a topic, which never hides a file from the agent.

The aim is to do better than grep and to give agents all of the relevant context, not some of it. The engine-local tool did that for its own engine's fields; in the kernel it failed because it could not read the kernel's fields and could not scale. Task-shaped commands carry what a kind of work needs, so the lookup cannot skip or half apply it; guidance alone lifted plain search from 0.87 to 0.96, but took twice the steps. Reading fields by declared type keeps one home for field knowledge and serves every engine's kinds, so every kind that holds context is found through its template's metadata. A kind-level `governed_by` gives every kernel record a stated governance tier for a handful of lines, with no record edited.

The tool must stay fast as records grow. Resolving links when read, through indexes, removes the build's quadratic cost without a second store to keep in step, and git's view of changes keeps the up-to-date check cheap. On synthetic repositories of Decisions citing one another, one machine, single runs (`benchmarks/context_at_scale.py`): at 10,000 files a cold build took 9.7 s, the up-to-date check 0.19 s, a refresh after 100 changed files 0.54 s, `cited-by` 0.02 s; at 100,000 files 226 s, 0.81 s, 1.50 s and 0.24 s, and a topic query 1.05 s. The tool it replaces took 190 s for a cold build at 10,000 files.

On one small kernel change, reviewers given the tool's answers finished in 59 s against 78 s, in 12 requests against 16, with 451,964 cached tokens against 714,661, but used more fresh tokens (177,114 against 120,588) and reported fewer findings (2 against 6, all advisory, one run per cell). That change needed little search, so it did not reach the regime the tool was built for, and the result is a direction, not a measured size. The reviewer instructions say the answers are a starting point, not the bound of the review, and the miss log keeps measuring whether agents still fall back to search.

The graph is only as complete as the relations the files state. In the first engine built, stated governance is what let a tool reach 0.97 to 1.00 of what governs a record and say so truthfully; without it, 0.39 of the governing set stayed certain. A kind-level `governed_by` gives every kernel record a certain tier for a few lines, and a per-record field adds the relations that are a record's own, which the records' prose already stated for about thirty links. A consideration record lifts little on its own, since folder names already show most passes, but it states the passes names cannot show and the earlier work in another consideration that nothing else links. A search for a renamed ID found 0.074 of what changed with the record, so a citation must name the current record; the tool still answers a former name from git's renames, so no field repeats what history holds. About 85 relations were stated only in prose, six in ten of the sentences flagged real ones, so that check warns rather than blocks, and it counts a citation only when it follows the relation word closely, which kept its flags on the kernel's own records to the one real relation.

An engine's records cite the kernel's, so an engine's index that held only its own files would leave those citations unresolved and its governance tiers short. The kernel's records sit in the installed package, outside git, and change only with the pin, so they get an index of their own, compared by time and size, rather than being copied into each engine's. Separate indexes ranked by their own statistics rank a file by which index holds it: in the first context-tool consideration, merging each index's own scores lost 0.15 nDCG@10, and statistics summed over every index reproduced one combined index on 40 of 40 queries. Each row's weighted count of a phrase is recovered from its one-phrase score and scored again with the summed statistics, which a test holds equal to one index of the same files.

Offered the tool as the only way to read the repository, reviewers missed two findings on Decisions that every other reviewer found; `read` then gave a long Decision's outline first, inviting a reviewer to stop at the headings. A Decision's reasons run across its options, Rationale and Consequences, so it is given whole. A reviewer's shell is limited to named commands where the harness supports it, and a definition that left the tool out would have left reviewers unable to run it.

**When to revisit:** when the miss log shows agents falling back to search for something a record question should have answered; when a battery run on a change that needs search shows reviewers given the tool's answers finding less than reviewers without them; when a logged miss is a relevant file that shares no word with any query a session tried (embeddings); or when a refresh or a `cited-by` passes a second at the sizes engines reach.

## Options Considered

### Rebuild the engine-local tool in the kernel, with the measured fixes (chosen)

Bring its design (a per-repository SQLite cache rebuilt from the files, recipes) into the kernel's layers, reading fields by declared type, with task-shaped commands, the literal scan inside, and git-based change detection.

**Advantages**

- One call answers what a reviewer or session would search for in many turns, so a battery of up to 30 reviewers does not repeat the same search 30 times; with such a tool, one engine's runs fell from over 30 minutes to a few.
- A record answer is complete and says so, so agents do not fall back to exploring by hand, which is where time and tokens balloon.
- Every engine gets the same tool and every fix with its pin, and can read other engines' context through it.
- Stays fast as records grow: no quadratic build, no full-table deletes.

**Disadvantages**

- Complete only over what the files state; the kernel states little governance per record yet.
- Recipes and their fixtures need curating as kinds of work grow.
- On a change that needs little search, reviewers given its answers used more fresh tokens and reported fewer findings in one run.

### Rank each index by its own statistics and merge the scores

Answer over the repository's index and the pinned kernel's, each scored on its own, and interleave the results by score.

**Advantages**

- FTS5's own `bm25()` serves each index, so no scoring is written in the tool.
- Faster than rescoring at large sizes.

**Disadvantages**

- A file's rank depends on which index holds it; the merge lost 0.15 nDCG@10 against one index of the same files.
- No test can hold the merged order equal to one index's.

### Copy the engine-local tool unchanged

**Advantages**

- Already built, and already shortened that engine's battery runs.

**Disadvantages**

- Reads 2 of the kernel's 58 typed links and none of its statuses, so its answers miss most of what governs or cites a kernel record.
- Its build and its deletes do not survive tens of thousands of records.

### Plain search with written guidance only

**Advantages**

- Nothing to build or keep current.

**Disadvantages**

- Every agent repeats the search, in about twice the steps, and a grep misses links that a later step goes back for.
- No agent can say truthfully that it found everything.

### Keep each renamed record's former names in a field

A `former_slugs` list on every kind, written at each rename, which citations of a former name resolve against.

**Advantages**

- A former name resolves without reading history, in a shallow clone too.

**Disadvantages**

- A field on every kind repeats what git's renames already record, and a rename that forgets it leaves the citation resolving silently as retired.
- Citations of the former name stay in place, so a search for the current ID still misses them.

## Consequences

- `engine-context-retrieval` and `task context` exist in the kernel; an engine reaches them by moving its pin, and an engine with a copy of its own can then drop it and keep only its own recipes.
- `record-kinds.yaml` declares `governed_by` for each kernel kind, and the declaration check accepts it.
- The review context grows by the answers it carries; the reviewer instructions name the tool.
- `record-kinds.yaml` declares the per-record governance fields and the consideration kind, with its template and `engine-record new consideration`; the kernel's registries and guardrails state the relations their prose already gave.
- `REF_FORMER_NAME` (blocking) and `RELATION_IN_PROSE` (a warning) run in every repository's lint.
- An engine's index answers over its pinned kernel's records (`engine-context-retrieval` keeps them in `pinned-kernel.sqlite` beside the repository's index), ranked with the repository's as one index; a project's own kinds are read in that project; the kernel's Decision kind is declared `read_whole`; the checklist reviewer template allows `engine-context-retrieval` among its shell commands.
- How sessions and agents use the tool is the standard `guideline:finding-context`.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
