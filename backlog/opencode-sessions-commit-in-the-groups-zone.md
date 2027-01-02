---
backlog_item_uuid: fe710def-4afb-42a0-bf42-1291533f28de
backlog_item_slug: opencode-sessions-commit-in-the-groups-zone
title: "OpenCode sessions commit in the group's zone by default, through a plugin or a wrapper"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [gap]
discovered_on: 2026-12-31
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium}
trigger: "A member runs an OpenCode session that commits in a repository the kernel's hooks govern"
concerns: [change-control]
cites_decisions:
  - {document_kind: decision, document_uuid: 424482e2-51fd-42a4-b7fe-30ed87952d77, document_title: "Commits are dated in UTC unless a group names its zone, and the commit hook refuses a date in another"}
---

# OpenCode sessions commit in the group's zone by default, through a plugin or a wrapper

## What

An OpenCode session's commits are dated in the group's commit zone (UTC by default) without anyone setting `TZ` by hand, as a Claude Code session's are through the `env.TZ` that `engine-harness install` writes. OpenCode's configuration has no key for that, so it is reached through a plugin or a wrapper.

## Why It Matters

Until then an OpenCode session commits in the machine's local zone: the commit hook refuses each such commit (`guideline:changes-and-commits` § Commit Dates), so the local offset is never published, but every refusal costs a retry with `TZ` set on the command, and a session that does not know the fix stops. The default that keeps the offset out holds for one supported harness and not the other.

## Context to Resume

Found during: the request that made UTC commits the engine default (`decision:2026-12-31-commits-are-dated-in-utc-unless-a-group-names-its-zone`).

- OpenCode's configuration (opencode.ai, "Config", https://opencode.ai/docs/config/, read 2026-12-31) has no key that sets an environment variable for its shell tool or its process: `shell` only chooses the shell, and `{env:VARIABLE_NAME}` reads a variable into a config value. Its `plugins` key loads plugins from packages or local plugin directories, and plugins in a project's `.opencode/plugins/` are found without it (opencode.ai, "Plugins", https://opencode.ai/docs/plugins/, read 2026-12-31).
- A plugin's shell hook can set the variable: `ctx.shell.hook("create.before", …)` may "modify shell commands, working directories, timeouts, executables, or environment variables before execution", through the event's `env` (opencode.ai, "Server plugins" § Shell, https://opencode.ai/docs/build/plugins/server, read 2026-12-31). Not yet tested live.
- The kernel already ships an OpenCode plugin, `.opencode/plugins/engine-stop-guard.js`, which `engine-harness install --harness opencode` writes and refreshes (`guideline:harness-support` § Notes, 2 and 17); it could register the shell hook, or a second plugin beside it could.
- A wrapper that starts OpenCode with `TZ` set works only when the member launches through it, and the commit hook alone, as today, refuses every local-zone commit and costs a retry.
- The zone comes from `commit_timezone.commit_timezone_for`, as Claude Code's `env.TZ` does; the plugin cannot read it at load without the kernel, so it would ask a kernel command, as the stop guard does.

## Intended Shape

1. A plugin `engine-harness install` writes for OpenCode sets `TZ` to the group's commit zone on every shell command through `create.before`, verified live and the test cited in `guideline:harness-support` § Notes.
2. Where the hook cannot carry it, a wrapper is installed and `guideline:harness-support` says to launch OpenCode through it.
3. `guideline:changes-and-commits` § Commit Dates, 2, names OpenCode beside Claude Code, and the commit-timezone Decision's revisit condition is met and answered.
