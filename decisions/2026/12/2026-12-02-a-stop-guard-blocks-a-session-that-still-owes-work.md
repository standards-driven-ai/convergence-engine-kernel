---
decision_uuid: a25e3e89-4fac-46a3-992e-5cb6ab74e43c
decision_slug: 2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work
title: "A stop guard blocks a session that still owes work"
record_schema_version: 1
scope: repository
decided_on: 2026-12-02
concerns: [session-conduct, guardrails]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z"}
related_records:
  - {record_kind: decision, record_uuid: 07fe331f-ee4b-4675-9537-a35bb80221bc, record_title: "A procedure declares its steps, and a run records each one"}
related_paths: [guidelines/stop-guard.md, guidelines/harness-support.md]
---

# A stop guard blocks a session that still owes work

## Challenge Statement

A session that starts work in steps can end before the steps are done, and nothing says so. No kernel tool guards against it; an engine that builds its own, such as a Claude Code Stop hook that blocks while a started release has pending steps, leaves every other engine to build another, and the copies drift. Procedures and their runs are now kernel data (`decision:2026-12-02-a-procedure-declares-steps-and-a-run-records-them`), so the first condition can be general. The guard has to serve more than one harness: Claude Code and OpenCode at launch, Gemini CLI and Codex later. It has to let a session hand long work, such as research, to subagents told not to stop until their own definition of done is met. And a guard that is built but not installed does nothing, while nothing installed a harness's tools when the harness was first used or when a newer kernel added one.

## Decision

- **`engine-stop-guard`** asks every registered condition what a session still owes and, when anything is owed, blocks the session's stop and names all of it, the next actionable item first, each with how to close it.
- **A condition** reads local files only and returns obligations. The kernel's one condition, `procedure-runs`, holds a session to what the procedure runs it started still owe, and to every run file that cannot be read, in the checkout and every worktree. An engine declares more in `stop-guard.conditions`, in `.engine-configuration/engine-managed/stop-guard.yaml`.
- **Every obligation has a legitimate way to end**: recording a state, or a skip with one of the procedure's skip reasons. Context, budget or a wish to stop is never one.
- **The guard never traps a session.** Per turn, it blocks at most six times in all and at most twice in a row over unchanged obligations; past either bound the session may stop and the person is told what is still owed, a run file that cannot be read named first with its repair. A condition that fails blocks once per session, then is passed over; a guard that fails as a whole never blocks.
- **A subagent is held only to the work it started itself**, under its own identity, with the same bounds.
- **One harness-neutral core, thin adapters per harness**: Claude Code's Stop, SubagentStart and SubagentStop hooks, and an OpenCode plugin on `experimental.idle`.
- **Installed just in time, by nobody.** `engine-harness install` is idempotent and is run at every session start by a bootstrap each harness runs itself. Every repository commits the bootstraps, Claude Code's `.claude/settings.json` and OpenCode's `.opencode/plugins/engine-stop-guard.js`, so a clone has them; these two project files are the only settings the installer writes, and it never writes a person's own configuration.
- **A bootstrap does nothing where the kernel is not installed** (a lockfile that does not name the kernel, or a pinned kernel without the command), and never blocks by accident: a failure to run is shown to the person, never read as a block.

The commands, conditions, bounds, subagent identities and installation: `guideline:stop-guard`; what each harness supports: `guideline:harness-support`.

## Rationale

The guard exists so that work a session takes on is finished or honestly closed, not dropped. Avoiding work an agent can finish within its budget is never a reason to set it down, so the guard accepts only a recorded state or a skip with a declared reason, never running short of context or budget. The same aim decides every other part: the guard must hold in every harness the engines run in, must hold subagents doing delegated work to theirs, must be present wherever a harness is used, and must never trap a session, since a trapped session is as costly as a lost one.

Conditions as functions keep the guard ignorant of any one kind of work, so a release, a review or an engine's own obligation each plugs in without a change to the kernel, and the uses of the guard can grow. Reading only local files keeps every stop cheap and the answer repeatable. Asking every worktree follows where sessions work: in a linked worktree under `.claude/worktrees/`, while a harness names the checkout where the session began. Counting only a session's own runs, from the procedure Decision, keeps one session from being held to another's work.

The loop bounds weigh persistence against trapping. They are per turn because the counts reset only on a fresh stop: in Claude Code, `stop_hook_active` is false on the first stop of a turn and stays true at every later stop of it, tool calls between them included (observed 2026-12-05 with Claude Code 2.1.336: a hook that blocked three times, each time asking for a shell command first, saw `false`, then `true` three times); in OpenCode, the plugin clears its flag on the `prompt` hook, which a person's or a parent's prompt runs and the guard's own synthetic message does not (`src/convergence_engine_kernel/stop_guard/loop_guard.py`, `decide`). Six was chosen against Claude Code's own cap: after stop hooks continue a turn eight times in a row, Claude Code overrides the next block and ends the turn; the count resets each time the model calls a tool, and `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` changes it for Stop and SubagentStop alike (code.claude.com/docs/en/hooks § Stop input; code.claude.com/docs/en/env-vars; read 2026-12-05). The guard's six counts every block in the turn, tool calls or not, so it always ends a turn before the harness's cap could, and the guard, not the harness, tells the person what is still owed. It is not a limit on a procedure's length: a thirty-step, branching or looping procedure is worked through between stops, and a block is spent only when the session tries to stop with work owed. A session that tries to stop six times in one turn, for six different reasons, is not being moved by the reminders, and the person is better told. Two repeats over an unchanged list give a session one reminder after it ignores the first; recording anything changes the list and resets the repeats, so a session that is closing items is not released for repeating itself. A fresh stop is always blocked, so each turn begins with at least one reminder. Reporting a failed condition once rather than forever keeps a broken check from trapping a session.

A run file that cannot be read is the one obligation a session may be unable to close: repairing it can need the person, its history, or another session's knowledge of what it held. Holding the session until it is repaired would trap it on exactly the case where it may be stuck. Releasing it under the same bounds loses nothing, because the file stays owed by every session: the next stop of any session in the repository is blocked on it again, and the release notice tells the person which file is damaged and how to repair it.

A session may hand long work, such as research split across several subagents, to subagents told to keep going until their own definition of done is met, and there is no reason to block that. The definition can be a procedure the subagent starts and records. Holding it to that run, and to nothing else, gives the session's instruction teeth without trapping the subagent on work it never took on: a damaged run file or a failed condition is the session's to raise, and the session's own stop still is blocked on them. Claude Code gives a subagent's hooks its `agent_id` but gives its shell commands only the session's `CLAUDE_CODE_SESSION_ID` (code.claude.com/docs/en/hooks § Common input fields, § SubagentStart, § SubagentStop; code.claude.com/docs/en/env-vars; read 2026-12-05), so the identity is told to the subagent at its start through SubagentStart's `additionalContext`. A subagent that ignores it and uses the session's ID ties its runs to the session, which is then held to them: still bounded, still never a trap. OpenCode runs a subagent as a child session with its own ID, sets `OPENCODE_SESSION_ID` to it in its shell commands, runs the idle hook for it, and reports its `parentID` through `ctx.session.get` (OpenCode v2.4.4 source: `packages/core/src/tool/plugin/subagent.ts`, `packages/core/src/tool/plugin/shell.ts`, `packages/schema/src/session.ts`; read 2026-12-05).

The engines are to run in many harnesses, possibly several at once with one engine in each for the variety of their models, so the guard cannot depend on one. A feature that works in Claude Code is a Claude Code adaptation of a decision made once. Translating each harness at the edge keeps the decision in one tested place, and support for each is tracked in one matrix. A harness is supported only once its models have been tested with the engines, which is why Gemini CLI and Codex wait. OpenCode's docs site names no hook that can refuse a stop (opencode.ai/docs/build/plugins/server § Hooks, read 2026-12-02), but OpenCode v2.4.4's plugin package declares the experimental `experimental.idle` session hook, run just before a session goes idle, where admitted input continues the same execution; OpenCode's own goal plugin keeps sessions working through it (source at tag `v2.4.4`, read 2026-12-03). It behaves as a Stop hook does and was verified live (`guideline:harness-support` note 2). The `session.idle` event is deprecated and was not published by v2.4.4 when a session finished, so it cannot serve. Compaction needs no handling: OpenCode compacts a session in place, under the same ID (`packages/core/src/session/compaction.ts`), and sets `OPENCODE_SESSION_ID` afresh for every shell command, so a compacted session's commands still carry its ID; `experimental.session.compacting` belongs to the earlier plugin interface, and the current one's `compaction` hook only shapes the summary, which the guard does not need, since every block names everything owed again (read 2026-12-05).

Installing just in time, through a bootstrap each harness runs itself, installs for a harness only when it is used, and installs each new harness tool as soon as a kernel provides it, without anyone remembering to: the install is idempotent and quick, so it runs at every start. A bootstrap that must be added by hand is one most people never add: the guard was built, then found installed in no repository, because each needed someone to run the installer once in each harness. Committing the bootstraps removes that step: the scaffold writes them for a new engine, and every existing repository carries them, so cloning is the whole installation. One set of files fits every repository because each bootstrap checks for the kernel before anything else and does nothing without it; a workspace or the standards repository carries them at no cost, and an engine pinned to an older kernel starts guarding when its pin moves, with nothing for anyone to install. A bootstrap's failure must never become a block: Claude Code reads exit code 2 from a Stop hook as one, and uv exits 2 when it cannot run a command (code.claude.com/docs/en/hooks § Exit code 2, read 2026-12-08), so the bootstrap turns that code into a non-blocking error the person sees. A person's own settings belong to the person, and a hook installed there would run in every folder they open, so the installer writes only the repository's two files; owning only its own handlers keeps a person's or engine's other settings as they were.

**When to revisit:** when a third harness is supported; when a damaged run file is found outliving the sessions released past it; when OpenCode renames, stabilises or removes `experimental.idle`; when a condition needs the network or a model; when sessions are found stopping with work owed after the bounds release them; when Claude Code gives a subagent's shell commands its own identity; when a harness can run a command on its first use without a committed bootstrap.

## Options Considered

### A harness-neutral core with thin adapters (chosen)

**Advantages**

- The behaviour is defined and tested once; a new harness is a small translation, and its support is tracked in one matrix.
- The guard does not depend on any one harness, so engines can run in several harnesses, even at once, and hold alike.
- `check` gives any session, in any harness, the same list by hand.

**Disadvantages**

- The guard keeps a little state per session (`.engine-stop-guard/`, ignored by git) to count its blocks, since OpenCode passes no re-entry flag.

### A Claude Code hook only

**Advantages**

- Least to build: one hook for one harness.

**Disadvantages**

- OpenCode, the other launch harness, would have no guard.
- Each further harness would rebuild the decision, and the copies would drift.

### Release past the bounds whatever is owed, naming a damaged run file in the notice (chosen)

A run file that cannot be read is blocked on like any obligation and released under the same bounds; the release notice names it first, with what is wrong and the repair step.

**Advantages**

- The guard never traps a session, whatever it owes.
- Nothing is lost silently: the person is told the file and the repair, and every later session is blocked on it until it is repaired.

**Disadvantages**

- A session can end with a damaged run file still in place, if the person does not act on the notice; in OpenCode the notice reaches only the server log.

### Hold a session while a run file it cannot read is owed

A run file that cannot be read is exempt from the bounds: the guard blocks every stop until the file is repaired.

**Advantages**

- A damaged run cannot outlive the session that found it.

**Disadvantages**

- It traps a session that cannot repair the file, such as one without the history or the person needed to say what the file held; in Claude Code the harness's own cap of eight continuations then ends the turn with no notice from the guard.
- It breaks the rule every other obligation keeps, that the guard never traps a session.

### Six blocks a turn (chosen)

**Advantages**

- Six ends a turn before Claude Code's cap of eight could, whatever the session does between stops, so the person always hears from the guard rather than the turn ending silently.
- Counted per turn, it limits attempts to stop, not the length of a procedure: thirty steps, branches or repetitions are worked through between stops.
- A session that tries to stop six times in one turn is told no six times; the person learns what is left instead of the session being sent back without end.

**Disadvantages**

- A session determined to stop is released with work owed after six attempts, so the bound relies on the person acting on the notice.

### Eight blocks a turn

**Advantages**

- Two more reminders before a session is released, for long or branching procedures.

**Disadvantages**

- Claude Code's own cap of eight would then decide some releases, with no notice from the guard, and a session sent back six times in one turn is rarely moved by a seventh.

### Block on unchanged obligations only once, as the backlog item proposed

**Advantages**

- The fewest interruptions.

**Disadvantages**

- A session that ignores one block ends with its work owed; the bounded second repeat costs one more reminder and catches it.

### Hold a subagent to its own runs only (chosen)

**Advantages**

- A session can hand long work to subagents told to finish it, and each is held to its own definition of done.
- A subagent is never held to work it did not start, so a quick search is never sent back over its session's procedure.

**Disadvantages**

- In Claude Code the subagent must use the identity it is told at its start, since its shell commands see only the session's ID.

### Hold a subagent to everything its session owes

**Advantages**

- Needs no identity of the subagent's own.

**Disadvantages**

- Every subagent, a quick search included, would be held to its session's whole procedure and sent back on work it never took on.

### Do not guard subagents

**Advantages**

- Nothing to build.

**Disadvantages**

- A session's instruction that a subagent finish its work would go unenforced, so delegated research could stop part way with nothing said.

### A bootstrap per harness that installs at every start (chosen)

A Claude Code SessionStart hook and the OpenCode plugin's load each run `engine-harness install` for their own harness; `task install` detects the harness for a repository without one.

**Advantages**

- Installs only for a harness that is used, at its first use, and keeps every later session current with each tool a newer kernel adds.
- Runs within the repository and never touches a person's own settings.

**Disadvantages**

- The bootstrap must be in the repository before a harness can run it, so each repository commits it (the next option).
- The install runs at every session start; it is idempotent and quick, so the cost is small.

### Commit the bootstraps in every repository, doing nothing where the kernel is absent (chosen)

**Advantages**

- Nobody installs anything: a clone carries the bootstraps, and the first session builds the environment from the committed lockfile.
- One set of files fits every repository, engines, workspaces and the standards repository alike, so no repository needs a judgement about whether to carry them.
- An engine pinned to an older kernel is never held by a guard it does not have, and starts guarding when its pin moves.

**Disadvantages**

- The bootstrap is a longer shell command than the bare call, to tell a missing kernel from a failure and to keep a failure from blocking.
- Claude Code runs a repository's hooks only after the person trusts the folder (code.claude.com/docs/en/hooks § Workspace trust, read 2026-12-08); that is the harness's own step, taken once per folder.

### Write the bootstraps only when someone runs `task install` in each harness

**Advantages**

- A repository carries only what its harnesses use.

**Disadvantages**

- Rests on each person remembering a step per repository and per harness; it was not taken, and the guard ran nowhere.

### Install into a person's own configuration, as an advanced option

**Advantages**

- One install covers every repository the person opens.

**Disadvantages**

- Writes settings that belong to the person, and runs hooks in every folder they open, engine or not.
- A clone shared with someone else carries nothing, so the next person is back to installing by hand.

### Install at scaffold time only

**Advantages**

- Nothing runs at a session's start.

**Disadvantages**

- An engine created earlier never gets a new harness tool, and every engine gets every harness's files whether it uses that harness or not.

### Install from git hooks (post-checkout, post-merge)

**Advantages**

- Harness-neutral: runs whatever the harness.

**Disadvantages**

- Runs on git operations rather than on a harness's use, cannot tell which harness is in use, and so installs for harnesses never used.

### Leave installing to the agent, through the working agreement

**Advantages**

- No hook at all.

**Disadvantages**

- Rests on a model following an instruction, which can be missed, leaving the guard uninstalled.

## Consequences

- A new engine has both bootstraps and every adapter from the scaffold (`.claude/settings.json`, written by the installer's own merge, and `.opencode/plugins/engine-stop-guard.js`); every other repository, the kernel's own, workspaces and the standards repository included, commits the same two files once (`guideline:stop-guard` § Installing).
- The `harness` settings (`.engine-configuration/engine-managed/harness.yaml`) have no install scope.
- OpenCode's adapter rests on an experimental hook, and a released session's notice reaches only the server log there (`guideline:harness-support`).
- `engine-procedure`'s open runs now carry their resolved procedure, so the guard names each step's states and skip reasons.
- A subagent in Claude Code that should be held to its work starts its runs with the identity SubagentStart gives it.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
