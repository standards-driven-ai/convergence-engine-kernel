---
decision_uuid: 9763ff34-76f3-48b7-93af-43bc1e4de430
decision_slug: 2026-12-09-the-kernel-finds-the-group-workspace-from-a-machine-setting
title: "The kernel finds the group workspace from a machine setting, and group files are never written into engine repositories"
record_schema_version: 1
scope: repository
decided_on: 2026-12-09
concerns: [repository-structure, privacy]
decision_form: directive
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-09, stated_at: "2026-12-09T11:36:17Z"}
revises:
  - {record_kind: decision, record_uuid: 962d60ad-9d81-4cfe-91df-5509a8f56a91, record_title: "The group's configuration is one file in its workspace, read by one reader in a fixed order", section: Decision}
related_records:
  - {record_kind: guideline, record_uuid: 88e96158-457b-49cf-9154-030eb3237b34, record_title: "Members, Grants and Ratification"}
  - {record_kind: decision, record_uuid: 3ffb5d9b-06a0-4e23-a55a-afc511061d7f, record_title: "Ratification is one mark, backed by a member's grant of a capability"}
---

# The kernel finds the group workspace from a machine setting, and group files are never written into engine repositories

## Challenge Statement

An engine acting for a group, such as the steward, needs that group's `group-configuration.yaml`, and may need the group workspace itself. The configuration reader found the group workspace only through a repository's own `.engine-lint.yaml`, and an official repository names no workspace (`guideline:members-and-grants` § Where Members and Grants Are Read), so the reader read the official repository itself. An engine acting for a group needed a lookup of its own to find the group workspace, each engine would repeat it, and a group's files could end up written into an engine's repository. The kernel also offered no identifier for the host that wrote a record.

## Decision

- **The kernel owns finding the group workspace, and group files are never written into engine repositories.**
- **Which group workspace a machine acts for is a kernel machine setting**, in the kernel's machine configuration directory, the same place as the workspace directory `workspaces.yaml`. It names the workspace by `workspace_uuid`, resolved through the workspace directory, and is written by a kernel tool command extending the existing configuration command.
- **The kernel's configuration reader resolves the group workspace from that setting**, so an engine acting for a group reads that group's `group-configuration.yaml` with no lookup of its own.
- **No environment variable is used**, and an engine's `.engine-lint.yaml` never names a workspace.
- **The same machine setting keeps a `host_uuid`**, minted once per machine by a kernel tool as a random version 4 UUID, so that records an engine writes can name the host that wrote them. A public reader returns it.
- **Every key is described** in the registry `guideline:configuration` § Every Key Is Described requires.
- **The kernel setting is the one place a machine names its group workspace**, under a kernel-owned name; an engine keeps no setting of its own for it.

The rules in full: `guideline:configuration` § This Machine's Settings and § Group Configuration.

## Rationale

Finding the group workspace is work every engine acting for a group needs unchanged, so the kernel owns it, once, and no engine repeats the lookup. The setting is the machine's, beside the workspace directory, so official repositories stay linked to no workspace and no group's files are written into them; naming the workspace by its UUID leaves its path to the workspace directory alone. The host UUID exists so that records an engine writes can name the host that wrote them.

**When to revisit:** when one machine must act for more than one group at once.

## Options Considered

No alternative was weighed: this Decision records a directive.

## Consequences

- The configuration reader finds the group workspace in order: the one a workspace's `.engine-lint.yaml` names; the repository itself, when it is a workspace naming no other; else the one this machine acts for. Setup writes `group-configuration.yaml` only in a workspace.
- An engine acting for a group drops any lookup of its own and reads the group workspace and the host UUID through the kernel.
- The pre-merge gate and `sign-statement` read an official repository's members and root grant from the group workspace this machine acts for, each source decided at the merge base, and refuse when the machine names none (`guideline:members-and-grants` § Where Members and Grants Are Read, 5).

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
