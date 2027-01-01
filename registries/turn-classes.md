---
registry_uuid: dbb979c7-42c0-4c67-b3f5-a09efd77cd12
registry_slug: turn-classes
title: "Turn Classes"
record_schema_version: 1
standing: active
governed_by:
  - {record_kind: decision, record_uuid: 420d3dda-0e38-4ab4-bdc7-b9c533adcbfc, record_title: "Every review run records what it reviewed, its size and its full cost"}
  - {record_kind: guideline, record_uuid: cc20c27a-7a46-4357-9a7f-3cccf33c2568, record_title: "Review Battery"}
---

# Turn Classes

What each turn of a reviewer was spent on: the one home of every class's definition, used by `engine-review classify-turns`, by each reviewer's `turns_by_class` in a run log, and wherever turn counts are presented, so each figure can be explained in these words (`decision:2026-12-16-every-review-run-records-its-scope-size-and-full-cost`; `guideline:review-battery` § Costs).

A **turn** is one request a reviewer makes to the model. A reviewer reads the change, checks it against the repository's standards and records, and reports what it found; each turn is one step of that work, and each turn sends again everything the reviewer has gathered so far, billed as cache reads (Anthropic, "Pricing" § Feature-specific pricing > Prompt caching, https://platform.claude.com/docs/en/about-claude/pricing, read 2026-12-31), so turns, more than what is read, drive what a review costs. A turn is classed by the first thing it asked for: its first tool call, or the report when it asked for none.

Classes nest. A class with a parent is a kind of that parent: a count for the parent includes its subclasses, so a total can be shown with or without the split. A turn is counted once, under its most specific class.

| Value | Part of | Meaning |
| --- | --- | --- |
| `read-change` | | Reading the change under review: its diff, or a file it changed, read in full or in part |
| `list-change` | `read-change` | Listing what changed without reading it: the names of the changed files, the size of each change, or the commits of the reviewed range |
| `read-reference` | | Reading the material the change is judged against: a standard, a ruling, a record or another file of the repository that the change did not touch, directly or through the context tool |
| `read-battery-files` | | Reading the review's own instructions: the reviewer's definition, the review context and the task it was given |
| `read-saved-output` | | Reading back an answer too long to be returned whole, which the agent harness saved to a file (Claude Code, "Explore the .claude directory" § Application data > Cleaned up automatically, `tool-results/`, https://code.claude.com/docs/en/claude-directory, read 2026-12-31); it follows a turn of any class |
| `re-read` | | Reading a file or record this reviewer has already read in this review, whether the same part again or another part of it |
| `search` | | Searching for a word or pattern: in the repository, by the context tool's search or by any search command or tool; or among the harness's tools or on the web, by its search tools |
| `history` | | Looking up the repository's history: commit messages, when or why a line changed, by `git log` without a diff, `git blame` and the like, whatever file it names |
| `repository-state` | | Checking what the checkout holds or where it stands: the branch, the status, the files in a folder, their sizes |
| `run-check` | | Running a tool to check something, such as the linter, the tests or another of the engine's tools |
| `tool-help` | | Asking a tool how it is used (`--help`) |
| `report` | | Writing the findings: the hand-back, a report written to a file, or a turn that asked for nothing |
| `other` | | Anything else; listed by what it did, so a new kind of turn shows up rather than hiding in a class |

## How a Turn Is Classed

The rules are applied in this order, and the first that fits decides. What a command does decides before the paths it names, so `git log` on a changed file is a history lookup and `grep` over a changed file is a search.

1. **A turn with no tool call** is `report`; so is a turn whose first call writes a file or hands the findings back.
2. **Reading a saved output.** A read of a file the agent harness saved a too-long answer to is `read-saved-output`.
3. **A shell command of several parts** (joined by `&&`, `||`, `;` or `|`) is classed by its first part; a first part that only moves into a folder, prints, sets a variable or does nothing (`cd`, `echo`, `printf`, `export`, `set`, `true`), or shows the checkout's state (a `repository-state` command of rule 4), gives way to the next.
4. **What the command does:** asking for `--help` is `tool-help`; a search command or the context tool's search is `search`; `git diff`, `git show` of a commit and `git log -p` are `read-change`, or `list-change` when they list names, sizes or statistics only (`--stat`, `--dirstat`, `--name-only`, `--name-status`, `--numstat`, `--shortstat`, `--summary`); `git log` over a range of commits (`BASE..HEAD`) without a diff is `list-change`; any other `git log`, `git blame` and `git shortlog` are `history`; `git status`, `git branch`, `ls`, `wc`, `pwd`, `tree`, `stat`, `file`, `du` and the like are `repository-state`; the linter, the tests and the engine's other tools are `run-check`.
5. **Where a read is decided by what it reads** (a file read, a command that prints a file, `git show REVISION:PATH`): a file the change touched is `read-change`; the battery's own files (`.claude/agents/`, `.agent-definitions/`, `.opencode/`, `.claude/guard-reports/`) are `read-battery-files`; any other file of the repository is `read-reference`; anything outside it is `other`. The context tool reads records, never the battery's files: its `read`, `cited-by`, `governs`, `reach`, `gather` and `topic` are `read-change` when they name a record the change touched, and `read-reference` otherwise.
6. **A second read.** A turn that rule 2 or 5 would class as a read (`read-change`, `read-reference`, `read-battery-files` or `read-saved-output`) is `re-read` when it reads a file or record this reviewer already read, any part of it. Listing what changed is never a re-read.

## What the Counts Mean

- **Turns per reviewer** is the figure to watch over time: it falls when reviews take fewer turns, where a share of turns cannot, since shares always add up to 100%.
- **Same class in a row** is the share of a class's turns that follow a turn of the same class: steps a reviewer could have asked for together.
- **Which rules counted.** Stored counts are classed by these rules as they stood at the kernel commit that wrote them (`kernel_commit` in a run log, `backfilled_at_kernel_commit` in a backfill); counts classed by different rules are compared only after both are classed again by the same rules.
- **Looking inside a class.** Whenever a class's turns per reviewer moves between runs, or `other` grows, `engine-review classify-turns --inside CLASS` lists the commonest turns in it, so a class that hides two kinds of work is split, and the rules here are revised before more counts are stored.
