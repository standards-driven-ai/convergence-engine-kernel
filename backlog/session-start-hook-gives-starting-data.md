---
backlog_item_uuid: 2d7f8249-8c77-45fb-b6ff-019e9999e102
backlog_item_slug: session-start-hook-gives-starting-data
title: "A hook before the first turn gives the agent its starting data"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [idea]
discovered_on: 2026-12-19
discovered_by: "Replacing the workspace-directory environment variable with a local setting"
trigger: "When a session's first turns are spent finding which repository, workspace and group it is acting in"
concerns: [session-conduct, efficiency]
related_records:
  - {record_kind: decision, record_uuid: 1fe82790-5d8b-428a-87c6-ce87e1b63feb, record_title: "Every configuration key is read through one layered resolver, from one configuration directory per repository"}
---

# A hook before the first turn gives the agent its starting data

## What

A hook the harness runs before a session's first turn prints the few facts every session starts by finding: which repository it is in and whether it is an engine, a workspace or an official repository; the group workspace this machine acts for; the member, when known; and where the workspace directory is. Each comes from the configuration's resolver, never from an environment variable.

## Why It Matters

Today a session spends its first turns finding these facts, or relies on what it remembers of them. Settings are no longer named by environment variables (`decision:2026-12-19-every-configuration-key-is-read-through-one-layered-resolver-from-one-configuration-directory`), so a hook is how a session receives them without asking.

## Context to Resume

- Raised when the workspace directory became the local setting `local.workspace_directory` in place of an environment variable.
- A setting is still pulled when the work first needs it (`guideline:configuration` § Reading a Setting, 2): the hook gives only what every session needs, and nothing a session must re-read when it changes.
- How Claude Code's SessionStart hook hands its output to the agent: `guideline:harness-support` note 16. `guideline:harness-support` records no way yet for an OpenCode plugin to hand output to the agent before the first turn (note 17 says only what the plugin runs as it loads); finding one is part of this backlog item.

## Intended Shape

- An `engine-harness install` hook that runs `engine-config get … --json` for a fixed, small set of keys and prints a few lines.
- Its cost measured against the turns it saves before it is turned on by default.
- OpenCode gets the same hooks before the first turn, `engine-config notices` included: today only Claude Code runs it (`guideline:configuration` § Configuration in an Official Repository, 3), so an OpenCode session starting in an official repository is not told up front where the group workspace is laxer, though the repository's settings still apply.
