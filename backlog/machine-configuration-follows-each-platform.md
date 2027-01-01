---
backlog_item_uuid: 85cce464-8db3-4c9c-a5b6-147997b1f498
backlog_item_slug: machine-configuration-follows-each-platform
title: "The machine's configuration lives in each platform's configuration folder"
record_schema_version: 1
scope: repository
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-09
discovered_by: "Reviewing where the kernel reads a machine's own configuration"
trigger: "The first user on Linux with XDG_CONFIG_HOME set, or the first user on Windows"
concerns: [repository-structure]
related_records:
  - {record_kind: guideline, record_uuid: 88e96158-457b-49cf-9154-030eb3237b34, record_title: "Members, Grants and Ratification"}
---

# The machine's configuration lives in each platform's configuration folder

## What

The machine's own configuration, today the workspace directory at `~/.config/convergence-engine/workspaces.yaml` (or the file the local setting `local.workspace_directory` names), is read from one fixed path on every operating system. It ignores `XDG_CONFIG_HOME` on Linux and Windows' `AppData` folder, while the catalog cache beside it already honours `XDG_CACHE_HOME`. It should be read from each platform's configuration folder, with the current path as the fallback.

## Why It Matters

A Linux user who sets `XDG_CONFIG_HOME` expects every tool's settings there and will not find, or will duplicate, the kernel's; on Windows the fixed path lands in a dot-folder of the home directory that the platform's conventions do not use. The cache and the configuration then follow two different rules on one machine.

## Context to Resume

- The path and the setting: `workspace_directory_file` in `src/convergence_engine_kernel/configuration/sources.py`; read by lint and by `engine-record ratify` (`guideline:members-and-grants` § Where Members and Grants Are Read).
- The precedent that already follows the platform: `default_cache_path` in `src/convergence_engine_kernel/discovery/cache.py` (`XDG_CACHE_HOME`, else `~/.cache`).
- Any other machine-level file the kernel adds later should follow the same rule, so the rule belongs in one function.

## Intended Shape

- **Target:** one function gives the kernel's configuration folder: `local.workspace_directory` (for the workspace directory file) first; else `$XDG_CONFIG_HOME/convergence-engine` where set; else `%APPDATA%\convergence-engine` on Windows; else `~/.config/convergence-engine`, today's path, kept as the fallback so no existing machine moves. A file found only at the old path is still read. Tests cover each platform's branch with the environment stubbed.
- **Trigger:** the first user on Linux with `XDG_CONFIG_HOME` set, or the first user on Windows.
- **Gap meanwhile:** such a user keeps the file at `~/.config/convergence-engine/workspaces.yaml` or names it with `local.workspace_directory`.
