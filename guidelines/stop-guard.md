---
guideline_uuid: 0041f62a-cb11-4c82-9264-885655a2f7d8
guideline_slug: stop-guard
title: "Stop Guard"
record_schema_version: 2
standing: active
---

# Stop Guard

`engine-stop-guard` keeps a session from ending while it still owes work, and names that work. What it blocks on, how it avoids trapping a session, and why it is shaped this way: `decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work`. What each harness supports: `guideline:harness-support`.

## Commands

| Command | Does |
| --- | --- |
| `engine-stop-guard check --session-id ID [--json]` | Lists what the session owes, by condition, with how to close each item; exits 1 when anything is owed or a condition failed. Changes nothing |
| `engine-stop-guard decide --session-id ID [--continuing] [--subagent] [--json]` | Decides whether the session may stop now, applying the loop guard and remembering the verdict; `--subagent` holds it only to the work it started (§ Subagents). With `--json`, prints the verdict and exits 0; otherwise prints the block's reason and exits 1 on a block |
| `engine-stop-guard hook claude-code` | Claude Code's Stop hook: reads the hook input on stdin, prints Claude Code's decision |
| `engine-stop-guard hook claude-code-subagent-start` | Claude Code's SubagentStart hook: tells the subagent the identity its own runs carry; silent for an experiment's subject (§ Subagents) |
| `engine-stop-guard hook claude-code-subagent-stop` | Claude Code's SubagentStop hook: holds the subagent to its own runs; never holds an experiment's subject |
| `engine-harness install [--harness claude-code\|opencode]` | Installs what a harness needs in this repository (§ Installing) |

Every command takes `--root` (default: the current directory). `task stop-guard -- …` runs it in the kernel and in an engine.

The verdict `decide --json` prints is the contract every adapter reads: `decision` (`allow` or `block`), `reason` (for the session, when blocked), `notice` (for the person, when the session may stop although it still owes work), `obligations` and `errors`.

## Conditions

The kernel asks `procedure-runs` first: what each procedure run the session started (`started_in_session_id`) still owes, in the checkout and every worktree of its repository: each pending step, named by its path when it is nested, a branch not yet chosen, items not yet recorded, and the next repetition of a repeat that has not ended. Its message names, for each, the command that moves it on: for a step, the states that close it and the skip reasons it accepts; for a branch, its branches; for a repetition, how to begin it and, when the repeat has an `until`, how to record that it holds. A run file that cannot be read is owed by every session, since whose run it is cannot be known; it is named with what is wrong and how to repair it. Like every obligation it is released after the loop guard's bounds (`decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work` § Decision), and the release notice names it first, with the repair step.

An engine adds its own conditions in `.engine-stop-guard.yaml`, each a callable in the shape `pattern:stop-guard-condition`. A condition reads local files only: no network, no model call, nothing slow. Every obligation it returns must be closable by the session, by doing the work or by recording an honest reason it was not done: for a procedure run, a state, or a skip with one of the procedure's skip reasons. Running short of context or budget, or wanting to stop, is never such a reason. A condition that raises, cannot be imported, or returns anything but obligations is reported once per session and then passed over; a malformed `.engine-stop-guard.yaml` is reported the same way, under the condition named configuration, and the kernel's conditions are still asked. A guard that fails as a whole lets the session stop and reports the failure to the person; it never blocks.

## Limits

The guard never traps a session. The first stop of a turn is always blocked when anything is owed. Per turn (from a person's prompt, or a parent's prompt to a subagent, until the session stops), it blocks a session's stop at most six times, and at most twice in a row over an unchanged list of obligations; recording anything changes the list and resets the second count, never the first. Past either bound the session may stop, and the person is told what is still owed; the next prompt starts a fresh turn with fresh counts. No obligation is exempt from the bounds. The bounds count attempts to stop, not steps: a procedure of thirty steps, branches or repeats is worked through between stops. Six stays below Claude Code's own cap of eight continuations in a row, so the guard, not the harness, tells the person what was left. Why these numbers: `decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work` § Rationale.

## Subagents

A session may hand long work to a subagent and tell it not to stop until its own definition of done is met. The subagent records that definition as a procedure run it starts under its own identity, and the guard holds it to that run, and to nothing else: never to its session's runs, a run file that cannot be read, or a failed condition, which stay with the session. The same limits apply.

- **Claude Code** gives a subagent's shell commands only the session's `$CLAUDE_CODE_SESSION_ID` (`guideline:harness-support` note 14), so the SubagentStart hook tells the subagent its identity (the session's ID, `/agent/`, its agent ID) and the command to start a run with it; the SubagentStop hook holds it to those runs. A subagent that starts a run with the session's ID ties the run to the session instead.
- **An experiment's subject** is left alone. A subject is the agent an experiment measures (`guideline:consideration` § Roles and Grades), started by the kernel's `experiment-subject` agent definition; in a Claude Code workflow, `agent(prompt, {agentType: 'experiment-subject'})`. The hooks read the subagent's `agent_type` and, for that definition alone, add nothing to its context and never hold it, so nothing from outside the experiment reaches it through the guard. Any other subagent, a workflow's agent started without an agent type (`workflow-subagent`) among them, is told its identity and held as before. Why: `decision:2026-12-18-an-experiments-subjects-receive-only-what-the-experiment-gives-them`.
- **OpenCode** runs a subagent as a child session with its own ID, which its shell commands see as `$OPENCODE_SESSION_ID` (`guideline:harness-support` note 15); the plugin asks OpenCode whether a session has a parent and, for a subagent, decides with `--subagent`.

## Compaction

Compaction changes nothing the guard relies on. A run names the session that started it on disk, and the guard's memory is keyed by that ID on disk too, so neither lives in the conversation. Claude Code's reference names `/clear` and resuming as what changes `$CLAUDE_CODE_SESSION_ID`, not compaction (code.claude.com/docs/en/env-vars, read 2026-12-05). OpenCode compacts a session in place under the same ID and sets `$OPENCODE_SESSION_ID` for every shell command, and its shell tool's description tells the model the variable, so a compacted session still starts runs under its own ID. `experimental.session.compacting` is a hook of OpenCode's earlier plugin interface; the current interface's `compaction` hook only shapes the summary, which the guard does not need: every block names everything still owed (`guideline:harness-support` note 2).

## What the Guard Remembers

`decide` and the hooks keep one small file per session in `.engine-stop-guard/sessions/`, named by a hash of the session's ID, to count consecutive blocks and remember which failures were reported. The directory writes its own `.gitignore`, so it is never committed. Deleting it only costs a session at most one extra block.

## Installing

Nobody installs the guard by hand. Every repository commits the two files that start it, so a clone has them, and the installer, `uv run --frozen engine-harness install`, keeps them current: it installs everything a harness needs in the repository, installs what a newer kernel adds when run again, and changes nothing when everything is current. Why, and the options weighed: `decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work` § Decision and § Options Considered.

| Harness | Committed file | How it keeps itself current |
| --- | --- | --- |
| Claude Code | `.claude/settings.json`: the SessionStart, Stop, SubagentStart and SubagentStop hooks, merged in: other keys and handlers are kept, and only the kernel's own earlier handlers (those running `engine-stop-guard hook` or `engine-harness install`) are replaced | The SessionStart hook runs `engine-harness install --harness claude-code --quiet` at every start |
| OpenCode | `.opencode/plugins/engine-stop-guard.js` | The plugin runs `engine-harness install --harness opencode --quiet` as it loads; a newer copy takes effect at the next start |

The same install renders the repository's harness-neutral agents and skills into each harness's own directory (`guideline:harness-support` § Agent and Skill Definitions); those are git-ignored, since each session renders its own.

- **Only those two files.** The installer writes nothing outside the repository and no other settings file: a person's own configuration belongs to the person.
- **A new engine** has both files from the scaffold, which writes exactly what the installer would.
- **A repository without them** (one created before the scaffold wrote them, or a workspace or the standards repository) has them added once, by a maintainer, from any checkout of the kernel: `uv run --frozen engine-harness --root PATH install --harness claude-code --harness opencode`. Commit the two files; leave the rendered agents and skills out.
- **Where the kernel is not installed** the files do nothing: each hook first checks that the repository's `uv.lock` names the kernel, and exits at once when it does not, so a workspace or the standards repository carries the same files at no cost. Where the lockfile names a kernel that predates a command, uv's report that the command is missing ends the hook quietly too, so an engine pinned to an older kernel is never held; the guard starts working there when its pin moves to a kernel that has it (`guideline:repository-routing`). Any other failure is shown to the person and never blocks: a hook turns uv's own exit code 2, which Claude Code reads as a block, into 1.
- **A fresh clone** needs nothing but uv: `uv run --quiet --frozen` builds the environment from the committed `uv.lock` the first time a hook runs. Claude Code runs a repository's hooks once the person has trusted the folder (code.claude.com/docs/en/hooks § Workspace trust, read 2026-12-08).

An engine adds `.engine-stop-guard.yaml` only when it declares conditions of its own.

To see it work, start a run (`uv run --frozen engine-procedure start PROCEDURE --session-id ID`; in Claude Code the ID is `$CLAUDE_CODE_SESSION_ID`, or the identity SubagentStart gives a subagent; in OpenCode `$OPENCODE_SESSION_ID`), then `uv run --frozen engine-stop-guard check --session-id ID`.
