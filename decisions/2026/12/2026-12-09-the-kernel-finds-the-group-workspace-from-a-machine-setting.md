---
decision_uuid: 9763ff34-76f3-48b7-93af-43bc1e4de430
decision_slug: 2026-12-09-the-kernel-finds-the-group-workspace-from-a-machine-setting
title: "The kernel finds the group workspace from a machine setting, and group files are never written into engine repositories"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [repository-structure, privacy]
decision_form: weighed
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T16:16:50Z"}
revises:
  - {record_kind: decision, record_uuid: 962d60ad-9d81-4cfe-91df-5509a8f56a91, record_title: "The group's configuration is one file in its workspace, read by one reader in a fixed order", section: Decision}
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability", section: Decision}
related_records:
  - {record_kind: guideline, record_uuid: 88e96158-457b-49cf-9154-030eb3237b34, record_title: "Members, Grants and Ratification"}
---

# The kernel finds the group workspace from a machine setting, and group files are never written into engine repositories

## Challenge Statement

An engine acting for a group, such as the steward, needs that group's `group-configuration.yaml` (now the group workspace's `.engine-configuration/group-managed/`), and may need the group workspace itself. The configuration reader found the group workspace only through a repository's own `.engine-lint.yaml` (now `lint.members_and_grants_workspace_uuid`, in `.engine-configuration/engine-managed/lint.yaml`), and an official repository names no workspace (`guideline:members-and-grants` § Where Members and Grants Are Read), so the reader read the official repository itself. An engine acting for a group needed a lookup of its own to find the group workspace, each engine would repeat it, and a group's files could end up written into an engine's repository. The kernel also offered no identifier for the host that wrote a record.

## Decision

- **The kernel owns finding the group workspace, and group files are never written into engine repositories.**
- **Which group workspace a machine acts for is a kernel machine setting**, in the kernel's machine configuration directory, the same place as the workspace directory `workspaces.yaml`. It names the workspace by `workspace_uuid`, resolved through the workspace directory, and is written by a kernel tool command extending the existing configuration command.
- **The kernel's configuration reader resolves the group workspace from that setting**, so an engine acting for a group reads that group's `group-configuration.yaml` (now the group workspace's `.engine-configuration/group-managed/`) with no lookup of its own.
- **No environment variable is used**, and an engine's `.engine-lint.yaml` (now `.engine-configuration/engine-managed/lint.yaml`) never names a workspace.
- **The same machine setting keeps a `host_uuid`**, minted once per machine by a kernel tool as a random version 4 UUID, so that records an engine writes can name the host that wrote them. A public reader returns it.
- **Every key is described** in the registry `guideline:configuration` § Every Key Is Described requires.
- **The kernel setting is the one place a machine names its group workspace**, under a kernel-owned name; an engine keeps no setting of its own for it.
- **Official repositories never depend on a workspace.** The kernel, the standards repository, the engines and the steward work with no workspace present and never point to one; the setting is for engines and the steward to find the group workspace they act for. Members and grants govern the work done in workspaces. In an official repository the members-and-grants gate does not apply, and GitHub permissions and signed commits govern for now; lint, ratify and the gate there never read members or grants from any workspace. How a tool tells an official repository: `guideline:members-and-grants` § Where Members and Grants Are Read, 1 and 5.

The rules in full: `guideline:configuration` § This Machine's Settings and § Reading a Setting.

## Rationale

Finding the group workspace is work every engine acting for a group needs unchanged, so the kernel owns it, once, and no engine repeats the lookup. The setting is the machine's, beside the workspace directory, so official repositories stay linked to no workspace and no group's files are written into them; naming the workspace by its UUID leaves its path to the workspace directory alone. The host UUID exists so that records an engine writes can name the host that wrote them. An official repository that read members from the machine's group workspace would depend on whichever workspace the merging machine acts for, and would pass or fail by that machine's setting; the maintainer ruled that official repositories depend on no workspace, so until a public home for members and grants exists (`backlog:public-member-keys-and-grants`) their merges are governed by GitHub permissions and signed commits.

**When to revisit:** when one machine must act for more than one group at once.

## Options Considered

### A kernel machine setting beside the workspace directory, naming the workspace by its UUID (chosen)

**Advantages**

- The kernel finds the group workspace once, for every engine and the steward, and no engine repeats the lookup.
- No repository names a workspace, so official repositories stay linked to none, and the workspace's path stays the workspace directory's alone.
- The host UUID has a home beside it, written by the same command.

**Disadvantages**

- A machine acts for one group at a time.
- A machine with no setting finds no group workspace, so a tool that needs one refuses and names the command to run.

### An environment variable naming the group workspace

**Advantages**

- Nothing is written to disk, and a shell can point elsewhere for one run.

**Disadvantages**

- It is set per shell, so a hook, a scheduled run or a new session can each see a different value, or none.
- It sits outside the registry that describes every key.

### Each engine keeping its own setting or lookup

**Advantages**

- An engine controls how it finds the workspace it acts for.

**Disadvantages**

- Every engine repeats the same lookup, and two engines on one machine can disagree on which group they act for.
- An engine with its own lookup can end up writing a group's files into its own repository.

### The repository's `.engine-lint.yaml` (now `.engine-configuration/engine-managed/lint.yaml`) naming the group workspace

**Advantages**

- It is already how a workspace names the workspace that holds its members and grants.

**Disadvantages**

- An official repository would name a workspace, linking it to one group and naming that group's workspace in public.

## Consequences

- The configuration reader finds the group workspace in order: the one a workspace's `.engine-lint.yaml` (now `lint.members_and_grants_workspace_uuid`) names; the repository itself, when it is a workspace naming no other; else the one this machine acts for. Setup writes `group-configuration.yaml` (now `.engine-configuration/group-managed/`) only in a workspace.
- An engine acting for a group drops any lookup of its own and reads the group workspace and the host UUID through the kernel.
- `decision:2026-11-26-ratification-is-a-mark-backed-by-a-grant` § Decision, "a mark counts only when a statement its member signed covers it", now holds where members and grants govern; in an official repository `engine-review gate` says it does not apply and passes (`guideline:members-and-grants` § Where Members and Grants Are Read, 1 and 5).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
