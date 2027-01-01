---
decision_uuid: 10852014-be03-46ea-a24b-6b36679cad0d
decision_slug: 2026-11-26-a-document-may-reference-another-workspace
title: "A document may reference a document in another workspace"
document_schema_version: 4
scope: {scope_kind: repository-wide}
decided_on: 2026-11-26
concerns: [privacy, sourcing]
ratified: {member_uuid: d34b098e-07cd-4331-9010-6bf509f0f0dc, capability: ratify-decision, ratified_on: 2026-12-08, stated_at: "2026-12-08T22:11:32Z", corrected_in: [5903f34815353606e49736009b6df79f1515201b]}
cites_backlog_items:
  - {document_kind: backlog_item, document_uuid: 4eabb7f9-2091-41db-b47e-a6e84e061b04, document_title: "Citing a document in another repository, and checking that it resolves"}
---

# A document may reference a document in another workspace

## Challenge Statement

Reference objects resolve only inside the repository being linted. When files moved between workspaces on 2026-11-25, each move left a pointer in prose that nothing checks. Work is expected to span workspaces more and more, and a gap in how it does so is cheaper to find and mitigate now than after documents depend on it. Reading across workspaces is not the problem: sessions already read several, and the context tool reads across workspaces through catalogue entries. The challenges are a reference that can be checked; related merges landing in two workspaces at different times; and audiences, since a workspace may belong to a group as well as to an individual (a member's private workspace, a member workspace the group can read, a group workspace), and a reference must not show one audience what belongs to another.

## Decision

- A reference object may carry `workspace_uuid`, naming the workspace that holds the cited document.
- A reference object without `workspace_uuid` resolves by UUID in a fixed order: this repository, then the pinned kernel version, then each pinned standard module. The UUID must be found in exactly one of them, or lint fails. Resolution is a lookup in the context tool's UUID index, not a scan, so it stays cheap with many standard modules.
- One directory of workspaces maps each workspace UUID to its local path and to who can read that workspace. It lives in the steward's workspace; without a steward, one file per machine does the same. A workspace does not declare which other workspaces it references.
- Lint resolves such a reference against the other workspace's default branch when that workspace is present, and reports it as unresolvable, as information and not an error, when it is absent.
- A reference cites only a document already merged on the other workspace's default branch. A change that adds a document in one workspace and a reference to it in another is merged referenced side first.
- A reference is allowed only when everyone who can read the referencing workspace can also read the target. So a group workspace may reference a member workspace the group can read, but not a private one. The check reads who can read each workspace from the directory, and who belongs to a group from the group's membership documents.
- A moved document keeps its UUID, so references to it survive; only the workspace changes.

## Rationale

The aim is that a reference across workspaces is as checkable as one within a repository, without making workspaces depend on each other's configuration and without leaking anything across an audience boundary. Adding the workspace to the reference object keeps the reference checkable with the same machinery as a local one, and survives moves because the UUID never changes; prose pointers, by contrast, rot silently.

A reference without a workspace still has to say where it points: this repository, the pinned kernel or a pinned standard module. A fixed resolution order with a uniqueness check gives it one answer, and a UUID that two places hold is caught rather than resolved by accident. With many standard modules, as in a large organization, a search through each would grow slow; a lookup in the context tool's UUID index keeps it a single query however many standard modules are pinned.

Where to look is the directory's job, and the directory is kept in one place for the same reason a fact has one home. A list in each workspace of the workspaces it references would force every workspace to change whenever any workspace is added or moved; one directory, kept by the steward that already tracks the group's workspaces, changes once. Reading who belongs to a group from the group's membership documents keeps that fact in its one home too.

Workspaces are split on purpose, so a piece of work that spans two is expected, and related merges landing at different times are the main risk. Citing only merged documents, and merging the referenced side first, means a reference never points at something review could still reject or that does not exist yet. Treating an absent workspace as information rather than an error lets a session work with only some workspaces checked out.

The readability condition replaces an earlier rule that only personal workspaces may reference business ones. That rule assumed two kinds of workspace; with groups owning workspaces too, it says nothing about most pairs. What matters is audience: even a title leaks, so a reference into a workspace with fewer readers would disclose to the wider audience something the target's owner did not share. Requiring every reader of the referencing workspace to be able to read the target rules that out whatever kind of workspace each side is, and still lets a group workspace cite a member workspace the group can read.

**When to revisit:** when workspaces are read from somewhere other than a local checkout; when prose citations across repositories get their own form.

## Options Considered

### A `workspace_uuid` on the reference object, resolved when present (chosen)

The reference object gains an optional `workspace_uuid`; one directory says where each workspace is and who reads it; a reference must not reach a narrower audience than its own.

**Advantages**

- One reference form, checkable with the same machinery as a local reference wherever both workspaces are present.
- Survives moves: a moved document keeps its UUID, and only the workspace changes.
- A reference without a workspace has one answer, and a UUID held in two places is caught.
- Resolution is one index lookup, cheap however many standard modules are pinned.
- Adding or moving a workspace changes one directory, not every workspace.
- Merging the referenced side first means a reference never points at unmerged or rejected work.
- The readability condition works for every kind of workspace, personal or group, and prevents disclosure through a reference.

**Disadvantages**

- An absent workspace leaves the reference unchecked until it is present.
- Changes spanning two workspaces must be merged in order.
- The directory must be kept current, and without a steward each machine keeps its own.

### Each workspace declares the workspaces it may reference

Each workspace's configuration lists the workspaces it references and where each one is found locally.

**Advantages**

- A workspace states its own dependencies, readable without a steward.

**Disadvantages**

- Whenever any workspace is added or moved, every workspace that lists it has to change.
- The same fact, where a workspace lives, is held in many places that can disagree.

### Prose pointers only

**Advantages**

- Nothing to build.

**Disadvantages**

- Nothing checks them; they rot silently, as the moves of 2026-11-25 showed.

### A fixed direction rule (personal workspaces may reference business ones, never the reverse)

**Advantages**

- Simple to state.

**Disadvantages**

- Does not fit group-owned workspaces, or a member workspace a group can read; it decides by the kind of workspace rather than by who can read it.

## Consequences

- The reference object gains optional `workspace_uuid`; workspaces gain a UUID and an entry in the directory of workspaces.
- The context tool's UUID index covers this repository, the pinned kernel and each pinned standard module, so lint resolves a reference and checks its uniqueness with one lookup.
- The reference forms move with the record-kinds work, before the first merge, so moved files get real references.
- The directory records who can read each workspace; how a group-owned workspace is created is decided with the group-workspace work, not here.

## Authors and Contributors

- **Authors:** `d34b098e-07cd-4331-9010-6bf509f0f0dc`
