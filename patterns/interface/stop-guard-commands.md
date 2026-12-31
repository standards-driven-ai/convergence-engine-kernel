---
pattern_uuid: 2fc857cd-7ad6-4599-af8a-34ddeb5ab9ee
pattern_slug: stop-guard-commands
title: "The Stop Guard's Commands"
record_schema_version: 2
scope: repository
standing: active
pattern_type: interface
related_paths: [src/convergence_engine_kernel/stop_guard/cli.py]
governed_by:
  - {record_kind: decision, record_uuid: a25e3e89-4fac-46a3-992e-5cb6ab74e43c, record_title: "A stop guard blocks a session that still owes work"}
  - {record_kind: decision, record_uuid: 97df6b54-4db6-42e8-8677-e8cdc00a76a9, record_title: "An experiment's subjects receive only what the experiment gives them"}
---

# The Stop Guard's Commands

## Applies To

The command-line interface of `engine-stop-guard`, and the `engine-harness install` command that sets up its hooks: what a person, a session or a harness hook types, what each command does and the exit code it returns. The harness adapters run the `hook` commands; a person or session runs `check` and `decide`. When the guard holds a session, and how it treats subagents and an experiment's subjects: `guideline:stop-guard`. Why: `decision:2026-12-02-a-stop-guard-blocks-a-session-that-still-owes-work`, `decision:2026-12-18-an-experiments-subjects-receive-only-what-the-experiment-gives-them`.

## Shape

### The Commands

| Command | Does |
| --- | --- |
| `engine-stop-guard check --session-id ID [--json]` | Lists what the session owes, by condition, with how to close each item; exits 1 when anything is owed or a condition failed. Changes nothing |
| `engine-stop-guard decide --session-id ID [--continuing] [--subagent] [--json]` | Decides whether the session may stop now, applying the loop guard and remembering the verdict; `--subagent` holds it only to the work it started (`guideline:stop-guard` § Subagents). With `--json`, prints the verdict and exits 0; otherwise prints the block's reason and exits 1 on a block |
| `engine-stop-guard hook claude-code` | Claude Code's Stop hook: reads the hook input on stdin, prints Claude Code's decision |
| `engine-stop-guard hook claude-code-subagent-start` | Claude Code's SubagentStart hook: tells the subagent the identity its own runs carry; silent for an experiment's subject (`guideline:stop-guard` § Subagents) |
| `engine-stop-guard hook claude-code-subagent-stop` | Claude Code's SubagentStop hook: holds the subagent to its own runs; never holds an experiment's subject |
| `engine-harness install [--harness claude-code\|opencode]` | Installs what a harness needs in this repository (`guideline:stop-guard` § Installing) |

Every command takes `--root` (default: the current directory). `task stop-guard -- …` runs it in the kernel and in an engine.

### The Verdict

The verdict `decide --json` prints is the contract every adapter reads: `decision` (`allow` or `block`), `reason` (for the session, when blocked), `notice` (for the person, when the session may stop although it still owes work), `obligations` and `errors`.

## Example

```
$ engine-stop-guard check --session-id 0190f3c2-7d1a-7b2e-9c4d-5e6f7a8b9c0d
$ echo $?
0
```

Nothing is owed, so `check` prints nothing and exits 0.
