---
backlog_item_uuid: 85cce464-8db3-4c9c-a5b6-147997b1f498
backlog_item_slug: machine-configuration-follows-each-platform
title: "The machine's configuration lives in each platform's settings folder"
document_schema_version: 6
scope: {scope_kind: repository-wide}
backlog_item_status: open
categories: [improvement]
discovered_on: 2026-12-09
written_by: {engine_uuid: 0f63a40f-56d9-494f-82af-fbef5e8bc1bb, agent_definition: {document_kind: agent_definition, document_uuid: 42f35593-6673-4d15-a76c-0be0a732f322, document_title: "Engine Delegate", version: v1+95da8a}, model: claude-opus-5-5, harness: claude-code, effort: medium, attested_in: {document_kind: attestation, document_uuid: 5ec64dcc-7127-4ad3-94e9-1e05313706aa, document_title: "What made this repository's earlier records"}}
trigger: "The first user on Linux with XDG_CONFIG_HOME set, or the first user on Windows"
concerns: [repository-structure]
cites_guidelines:
  - {document_kind: guideline, document_uuid: 88e96158-457b-49cf-9154-030eb3237b34, document_title: "Members, Grants and Ratification"}
---

# The machine's configuration lives in each platform's settings folder

## What

The machine's own configuration, today the workspace directory at `~/.config/convergence-engine/workspaces.yaml` (or the file `ENGINE_WORKSPACE_DIRECTORY` names), is read from one fixed path on every operating system. It ignores `XDG_CONFIG_HOME` on Linux and Windows' `AppData` folder, while the catalog cache beside it already honours `XDG_CACHE_HOME`. It should be read from each platform's settings folder, with the current path as the fallback.

## Why It Matters

A Linux user who sets `XDG_CONFIG_HOME` expects every tool's settings there and will not find, or will duplicate, the kernel's; on Windows the fixed path lands in a dot-folder of the home directory that the platform's conventions do not use. The cache and the configuration then follow two different rules on one machine.

## Context to Resume

Found during: Reviewing where the kernel reads a machine's own configuration.

- The path and the variable: `workspace_directory_file` in `src/convergence_engine_kernel/grants/workspaces.py`; read by lint and by `engine-document ratify` (`guideline:members-and-grants` § Where Members and Grants Are Read).
- The precedent that already follows the platform: `default_cache_path` in `src/convergence_engine_kernel/discovery/cache.py` (`XDG_CACHE_HOME`, else `~/.cache`).
- Any other machine-level file the kernel adds later should follow the same rule, so the rule belongs in one function.

## Intended Shape

- **Target:** one function gives the kernel's configuration folder: `ENGINE_WORKSPACE_DIRECTORY` (for the workspace directory file) first; else `$XDG_CONFIG_HOME/convergence-engine` where set; else `%APPDATA%\convergence-engine` on Windows; else `~/.config/convergence-engine`, today's path, kept as the fallback so no existing machine moves. A file found only at the old path is still read. Tests cover each platform's branch with the environment stubbed.
- **Trigger:** the first user on Linux with `XDG_CONFIG_HOME` set, or the first user on Windows.
- **Gap meanwhile:** such a user keeps the file at `~/.config/convergence-engine/workspaces.yaml` or names it with `ENGINE_WORKSPACE_DIRECTORY`.
