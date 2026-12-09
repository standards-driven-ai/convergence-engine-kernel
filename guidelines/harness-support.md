---
guideline_uuid: 7670a294-7ca8-4258-8759-7f0dbcb3c809
guideline_slug: harness-support
title: "Harness Support"
record_schema_version: 1
standing: active
---

# Harness Support

Which agent harnesses the kernel's features work in. Claude Code and OpenCode are the launch harnesses; Gemini CLI and Codex are listed but not yet supported, and none is supported until its models have been tested with the engines. Each cell is one of:

| Value | Meaning |
| --- | --- |
| `supported` | Works as the kernel documents it, through the harness's documented interface |
| `partial` | Works with a documented gap, named in the note |
| `unsupported` | The harness documents no way to do it |
| `unverified` | Not yet checked against the harness's own documentation, or not yet tested |

## Matrix

| Feature | Claude Code | OpenCode | Gemini CLI | Codex |
| --- | --- | --- | --- | --- |
| Stop guard (`guideline:stop-guard`) | `supported` [1] | `partial` [2] | `unverified` | `unverified` |
| Stop guard for subagents (`guideline:stop-guard` § Subagents) | `supported` [14] | `partial` [15] | `unverified` | `unverified` |
| Installed when first used (`engine-harness install`) | `supported` [16] | `supported` [17] | `unverified` | `unverified` |
| Git hooks (the pre-commit gate; pre-push when added) | `supported` [3] | `supported` [3] | `unverified` | `unverified` |
| Gate on a tool call (a harness hook before a command runs) | `supported` [4] | `partial` [5] | `unverified` | `unverified` |
| Subagents (the review battery's reviewers) | `supported` [6] | `partial` [7] | `unverified` | `unverified` |
| Agents limited to named shell commands (`shell_commands`) | `partial` [18] | `supported` [19] | `unverified` | `unverified` |
| Skills (the `review-battery` skill) | `supported` [8] | `partial` [9] | `unverified` | `unverified` |
| MCP servers | `supported` [10] | `supported` [11] | `unverified` | `unverified` |
| Blind readers and fixture reviewers as subagents of the session (`guideline:review-battery` § Session Agents) | `supported` [12] | `supported` [13] | `unverified` | `unverified` |

**Supporting every feature:** Claude Code.

## Notes

1. A Stop hook (`engine-stop-guard hook claude-code`). Its input carries `session_id` and `stop_hook_active`; it blocks with `{"decision": "block", "reason": …}` and warns the person with `systemMessage`; Claude Code ends a turn itself after stop hooks continue it eight times in a row, a count that resets each time the model calls a tool and that `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` changes (code.claude.com/docs/en/hooks § Stop and § JSON output, read 2026-12-02; § Stop input and code.claude.com/docs/en/env-vars, read 2026-12-05). `stop_hook_active` stays true at every stop of a turn after the first block, tool calls between them included (observed 2026-12-05 with Claude Code 2.1.336), so the guard's bounds are per turn. A session's shell commands see its ID as `CLAUDE_CODE_SESSION_ID`, the same value the hook receives, so `uv run --frozen engine-procedure start PROCEDURE --session-id "$CLAUDE_CODE_SESSION_ID"` ties a run to the session; the ID changes on `/clear` (code.claude.com/docs/en/env-vars, read 2026-12-02).
2. A plugin (`.opencode/plugins/engine-stop-guard.js`) on the `experimental.idle` session hook, which OpenCode runs when a session has finished its model work and would go idle, with `{sessionID, background}`; input the hook admits continues the same execution instead of the session going idle. On a block the plugin admits the reason as a synthetic message (`ctx.session.synthetic`), which runs no `prompt` hook, so the `prompt` hook marks a person's prompt as a fresh turn (OpenCode v2.4.4 source at tag `v2.4.4`: `packages/plugin/src/promise/session.ts` § `SessionIdle`, `packages/core/src/session/runner/llm.ts`; docs at `services/site/src/docs/content/build/plugins/server.mdx` § Sessions and § Prompt admission; read 2026-12-03). A session's shell commands see its ID as `OPENCODE_SESSION_ID`, which the shell tool sets and its description tells the model (`packages/core/src/tool/plugin/shell.ts`), so `uv run --frozen engine-procedure start PROCEDURE --session-id "$OPENCODE_SESSION_ID"` ties a run to the session. Verified live on 2026-12-03 with OpenCode v2.4.4 and a local model (`qwen2.5:3b` through Ollama 0.40.19): `$OPENCODE_SESSION_ID` equals the ID the hook receives; a session that owed nothing went idle after one `decide`; a session that started a run was sent back twice within one execution and then released by the loop guard, its notice in the server log; a person's next prompt reset the guard to a fresh stop. Compaction keeps a session's ID: OpenCode compacts in place (`packages/core/src/session/compaction.ts`), and the shell tool sets `OPENCODE_SESSION_ID` for every command, so a compacted session's runs and the guard's memory still match it; the plugin registers no compaction hook (`experimental.session.compacting` is the earlier plugin interface's name; the current one has `compaction`, which shapes the summary; read 2026-12-05). Gaps: the hook is experimental, and is documented in the plugin package's types and the changelog rather than on the docs site; a released session's notice goes to the server log, not to the person. OpenCode v2.4.4 publishes no `session.idle` or `session.status` event when a session finishes (it publishes `session.execution.succeeded`; observed 2026-12-03), so an adapter on `session.idle` never runs.
3. The gate is a git hook (`.githooks/pre-commit`, installed by `task install`); git runs it whatever the harness.
4. `PreToolUse` with a `Bash` matcher; exit code 2 or a `deny` decision refuses the call; the `if` filter is best-effort (code.claude.com/docs/en/hooks § PreToolUse, read 2026-12-02). The kernel ships no such hook yet.
5. `ctx.tool.hook("execute.before", …)` runs before a tool, with `tool`, `input` and `sessionID`; a throw refuses that call alone ("Only execute.before may reject a call; a rejection fails that call alone", OpenCode v2.4.4 source `packages/plugin/src/promise/adapter.ts`, read 2026-12-03). Verified live on 2026-12-03 with v2.4.4: a plugin that threw for one shell command left that command unrun and reported the error to the model as the call's result, and the session's next command ran. Gap: the docs site's V2 reference does not say a throw refuses the call (opencode.ai/docs/build/plugins/server § Tools, read 2026-12-02; unchanged at tag `v2.4.4`). The kernel ships no such hook yet.
6. `.claude/agents/`, rendered by `engine-harness install` (§ Agent and Skill Definitions). Claude Code watches the directory and uses a changed definition at the next delegation, without a restart (code.claude.com/docs/en/sub-agents § Write subagent files, read 2026-12-05).
7. `.opencode/agents/`, rendered by `engine-harness install` with `mode: subagent` (§ Agent and Skill Definitions). OpenCode reads agents only from its own directories, not `.claude/agents/`, and reloads them when a file there changes (v2.4.4 source `packages/core/src/config/plugin/agent.ts`, `packages/core/src/config/plugin/entry-observer.ts`, read 2026-12-05). A subagent always runs in the background, and the parent receives its report when it goes idle (docs `agents.mdx` § Modes, read 2026-12-05). Gap: rendered and parsed per the source, but the battery has not been run through OpenCode's subagents.
8. `.claude/skills/{name}/SKILL.md`, rendered by `engine-harness install` (code.claude.com/docs/en/skills § Choose where skills load, read 2026-12-05).
9. `.opencode/skills/{name}/SKILL.md`, rendered by `engine-harness install`; OpenCode also reads `.claude/skills/` for compatibility, at lower precedence, so its own copy is the one it loads (docs `skills.mdx` § Discovery and § Precedence, read 2026-12-05). A skill is loaded by the `skill` tool with its ID alone, so an argument such as the battery's mode is given in the prompt rather than after the command (§ Loading). Gap: the battery's steps have not been run in OpenCode.
10. code.claude.com/docs/en/mcp, read 2026-12-02.
11. opencode.ai/docs/mcp-servers, read 2026-12-02.
12. Rendered to `.claude/agents/` like every other agent ([6]); only a blind reader may run headless, with `claude -p` given only its task file (`guideline:review-battery` § Session Agents).
13. Rendered to `.opencode/agents/` with `mode: subagent` ([7]); only a blind reader may run headless; how it does on OpenCode is `backlog:blind-readers-on-other-harnesses`.
14. SubagentStart and SubagentStop hooks (`engine-stop-guard hook claude-code-subagent-start`, `… claude-code-subagent-stop`). Both inputs carry the session's `session_id` and the subagent's `agent_id`; SubagentStop adds `stop_hook_active` and blocks as Stop does, the subagent receiving the reason; SubagentStart cannot block but adds `hookSpecificOutput.additionalContext` to the subagent's context before its first prompt; the cap of eight applies to SubagentStop too (code.claude.com/docs/en/hooks § SubagentStart, § SubagentStop; code.claude.com/docs/en/env-vars § `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`; read 2026-12-05). The env-vars and hooks pages cited above name no variable that identifies a subagent to its shell commands (TODO(verify)), so SubagentStart tells it its identity. Tested with fixtures of the documented inputs, not yet live.
15. A subagent is a child session with its own ID, which its shell commands see as `OPENCODE_SESSION_ID`; the idle hook runs for it as for any session, and `ctx.session.get` reports its `parentID` (OpenCode v2.4.4 source: `packages/core/src/tool/plugin/subagent.ts`, `packages/core/src/tool/plugin/shell.ts`, `packages/core/src/session/runner/llm.ts`, `packages/schema/src/session.ts`; read 2026-12-05). The plugin decides with `--subagent` for a child session. Tested against a stand-in for the plugin context, not yet live; the gaps of note 2 apply.
16. A SessionStart hook runs `engine-harness install --harness claude-code --quiet` at every start; its stdout would become context, so it prints nothing (code.claude.com/docs/en/hooks § SessionStart, read 2026-12-05). Claude Code picks up direct edits to hooks in settings files through its file watcher (§ Configuration, read 2026-12-05). The hook must already be in `.claude/settings.json`, so every repository commits that file (`guideline:stop-guard` § Installing): the scaffold writes it, and `task install` run in Claude Code's shell writes it, detecting Claude Code from `CLAUDECODE=1` (code.claude.com/docs/en/env-vars, read 2026-12-05). Claude Code runs a command hook with `sh -c` on macOS and Linux (code.claude.com/docs/en/hooks § Exec form and shell form, read 2026-12-08); the hooks are tested under sh, bash and zsh.
17. The plugin runs `engine-harness install --harness opencode --quiet` as it loads, without waiting; a newer copy of itself takes effect at the next start. It does nothing in a repository whose `uv.lock` does not name the kernel. It must already be in `.opencode/plugins/`, so every repository commits it: the scaffold writes it, and `task install` run in OpenCode's shell writes it, detecting OpenCode from `OPENCODE=1`, which the shell tool sets (OpenCode v2.4.4 source `packages/core/src/tool/plugin/shell.ts`, read 2026-12-05).

18. An agent's `tools` names whole tools: listing `Bash` gives the whole shell, and a specifier such as `Bash(git push *)` in `disallowedTools` still removes the whole tool (code.claude.com/docs/en/sub-agents § Restrict which tools a subagent can use, read 2026-12-05). The renderer gives `Bash` whole, names the gap in the rendered file's front matter and in `engine-harness install`'s output, and the agent's instructions are the only limit. A `PreToolUse` hook in the agent's own front matter could enforce the list (§ Conditional rules with hooks); the kernel ships none yet.
19. Each command becomes a `shell` permission rule after a rule denying everything; the last matching rule wins, a pattern ending in ` *` also matches the bare command, and each command of a compound command is matched (OpenCode v2.4.4 docs `permissions.mdx`, read 2026-12-05). Tested against the documented rule shapes, not yet live.

## Agent and Skill Definitions

The kernel owns one harness-neutral source for every agent and skill a repository needs, and renders it for each harness when `engine-harness install` runs (`decision:2026-12-05-agents-and-skills-are-defined-once-and-rendered-per-harness`). A source is a Markdown file: plain data in YAML front matter, the instructions in the body.

Each source follows `pattern:agent-definition-source`. `engine-review write-reviewers` writes the battery's reviewers and skill here; an engine may write its own beside them.

| Field | Claude Code (`.claude/`) | OpenCode (`.opencode/`) |
| --- | --- | --- |
| Agent file | `agents/{name}.md` | `agents/{name}.md`, `mode: subagent` |
| `name`, `description` | `name`, `description` | the path is the ID; `description` |
| `model` | the ID as it is, or an alias | `anthropic/{ID}` |
| `tools` | `tools`: Read, Glob, Grep, Bash, Edit and Write, WebFetch, WebSearch | `permissions`: deny everything, then allow `read`, `glob`, `grep`, `shell`, `edit`, `webfetch`, `websearch` |
| `shell_commands` | not carried [18] | one `shell` rule per command [19] |
| Skill file | `skills/{name}/SKILL.md` with `name`, `description` | the same file under `.opencode/` |

- **Models.** A harness that should run a model under another name, a local model in OpenCode say, maps it in `.engine-harness.yaml`: `models: {opencode: {claude-opus-5-5: ollama/qwen2.5:3b}}`. A model a harness has no name for stops the install with an error; it is never dropped for the harness's default.
- **Gaps.** A field a harness cannot carry is named in a `# Not carried by …` comment in the rendered file's front matter and in `engine-harness install`'s output (left out under `--quiet`), and listed in the matrix above.
- **What install owns.** Each rendered file opens with a comment beginning `# Rendered by`; install rewrites only such files (and those `engine-review write-reviewers` once wrote straight into `.claude/`), stops rather than overwrite any other file in the way, and removes a rendered file whose source is gone. The rendered files are git-ignored: each session renders its own.

## Adding a Harness

A harness is supported once its models have been tested with the engines and each feature above is checked against its own documentation and, where the kernel ships an adapter, tested with fixtures of its documented shapes. It gets a renderer in `src/convergence_engine_kernel/harness/renderers.py` and a column in § Agent and Skill Definitions, every field it cannot carry returned as a gap. Record each cell's source and the date it was read.
